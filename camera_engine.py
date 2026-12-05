import cv2
import threading
import time
import pickle
import warnings
import platform
import ctypes
import pyautogui
import numpy as np
from PIL import Image
from vision_engine import HandTracker
from logic_core import MathHelper,FingerHelper,EMASmoother,StateMachine,SwipeDetector

warnings.filterwarnings("ignore")
pyautogui.FAILSAFE=False
pyautogui.PAUSE=0

class CameraEngine:
    def __init__(self,camera_index=0):
        self.is_windows=(platform.system()=="Windows")
        if self.is_windows:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass
            self.user32=ctypes.windll.user32
            self.screen_w=self.user32.GetSystemMetrics(0)
            self.screen_h=self.user32.GetSystemMetrics(1)
            self.cap=cv2.VideoCapture(camera_index,cv2.CAP_DSHOW)
            if not self.cap.isOpened():
                self.cap=cv2.VideoCapture(camera_index)
        else:
            self.screen_w,self.screen_h=pyautogui.size()
            self.cap=cv2.VideoCapture(camera_index)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
        self.cap.set(cv2.CAP_PROP_FPS,60)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE,1)

        self.running=False
        self.current_frame=None
        self.frame_id=0
        self.lock=threading.Lock()

        self.tracker=HandTracker()
        self.smoother=EMASmoother(smoothing=0.65,deadzone=4.0)
        self.state_machine=StateMachine(lock_time=2.0)
        self.swipe_detector=SwipeDetector(threshold=0.16,cooldown=0.85)

        try:
            with open("gesture_model.pkl",'rb') as f:
                self.mlp_model=pickle.load(f)
        except FileNotFoundError:
            self.mlp_model=None
            print("Warning: gesture_model.pkl not found. Run train_mlp.py.")

        self.fps=0
        self.latency=0.0
        self.raw_gesture="None"
        self.detected_gesture="None"
        self.system_state="LOCKED"
        self.hold_progress=0.0
        self.mode="CURSOR"

        self.is_left_clicking=False
        self.is_opening_file=False
        self.last_open_time=0.0
        self.last_cursor_pos=(self.screen_w//2,self.screen_h//2)
        self.cursor_speed=1.0
        self.use_depth_filter=True

        self.prev_draw_pt=None
        self.brush_hex="#00D2FF"
        self.eraser_tool_active=False
        self.eraser_radius=24
        self.draw_queue=[]
        self.erase_queue=[]
        self.eraser_cursor_pos=None
        self.clear_requested=False
        self.fist_clear_start=None

        self.banner_text=""
        self.banner_until=0.0
        self.frame_count=0

    def set_ema_smoothing(self,value):
        self.smoother.smoothing=float(value)

    def set_cursor_speed(self,value):
        self.cursor_speed=float(value)

    def set_depth_filter(self,state):
        self.use_depth_filter=bool(state)

    def set_mode(self,new_mode):
        self.mode=new_mode
        self.prev_draw_pt=None
        self.eraser_cursor_pos=None
        self.swipe_detector.reset()
        self.smoother.reset()

    def toggle_lock(self):
        self.system_state=self.state_machine.toggle_manual()

    def clear_canvas(self):
        with self.lock:
            self.draw_queue.clear()
            self.erase_queue.clear()
            self.clear_requested=True
        self.prev_draw_pt=None

    def set_brush_color(self,hex_color):
        self.brush_hex=hex_color
        self.eraser_tool_active=False

    def set_eraser_tool(self,enabled):
        self.eraser_tool_active=bool(enabled)

    def get_draw_commands(self):
        with self.lock:
            cmds=list(self.draw_queue)
            erases=list(self.erase_queue)
            eraser_pos=self.eraser_cursor_pos
            self.draw_queue.clear()
            self.erase_queue.clear()
            clear_flag=self.clear_requested
            self.clear_requested=False
            return cmds,erases,eraser_pos,clear_flag

    def _map_to_screen(self,frame,landmarks,w,h,freeze=False):
        span_x=float(np.clip(0.82/max(0.5,self.cursor_speed),0.45,0.92))
        margin_x=(1.0-span_x)/2.0

        span_y=float(np.clip(0.68/max(0.5,self.cursor_speed),0.40,0.76))
        margin_top=0.10
        margin_bottom=min(0.84,margin_top+span_y)
        actual_span_y=margin_bottom-margin_top

        x1=int(margin_x*w)
        y1=int(margin_top*h)
        x2=int((1.0-margin_x)*w)
        y2=int(margin_bottom*h)
        cv2.rectangle(frame,(x1,y1),(x2,y2),(0,210,255),1)

        if freeze:
            return self.last_cursor_pos[0],self.last_cursor_pos[1]

        index_tip=landmarks.landmark[8]
        norm_x=float(np.clip((index_tip.x-margin_x)/span_x,0.0,1.0))
        norm_y=float(np.clip((index_tip.y-margin_top)/actual_span_y,0.0,1.0))

        raw_x=norm_x*self.screen_w
        raw_y=norm_y*self.screen_h

        smooth_x,smooth_y=self.smoother.smooth(raw_x,raw_y)
        ix=int(np.clip(smooth_x,0,self.screen_w-1))
        iy=int(np.clip(smooth_y,0,self.screen_h-1))

        self.last_cursor_pos=(ix,iy)
        if self.is_windows:
            self.user32.SetCursorPos(ix,iy)
        else:
            pyautogui.moveTo(ix,iy)
        return ix,iy

    def start(self):
        self.running=True
        self.thread=threading.Thread(target=self._update,daemon=True)
        self.thread.start()

    def _update(self):
        prev_time=time.time()

        while self.running:
            ret,frame=self.cap.read()
            if not ret:
                time.sleep(0.005)
                continue

            frame=cv2.flip(frame,1)
            h,w=frame.shape[0],frame.shape[1]

            frame,landmarks,norm_data=self.tracker.process_frame(frame,self.use_depth_filter)
            self.frame_count+=1

            if norm_data is not None and self.mlp_model is not None:
                if self.frame_count%3==0 or self.raw_gesture=="None":
                    self.raw_gesture=self.mlp_model.predict(np.asarray([norm_data]))[0]

                index_up,middle_up,ring_up,pinky_up=FingerHelper.get_finger_states(landmarks)
                is_true_peace=(index_up and middle_up and not ring_up and not pinky_up)
                is_pointing=(index_up and not middle_up and not ring_up and not pinky_up)
                is_open_file=(index_up and pinky_up and not middle_up and not ring_up)
                is_three_fingers=(index_up and middle_up and ring_up and not pinky_up)

                if is_pointing:
                    self.detected_gesture="Pointing"
                elif is_open_file:
                    self.detected_gesture="Open_File"
                elif is_three_fingers:
                    self.detected_gesture="Spot_Eraser"
                elif self.raw_gesture=="Peace_Sign" and not is_true_peace:
                    self.detected_gesture="Other"
                else:
                    self.detected_gesture=self.raw_gesture

                self.system_state,self.hold_progress=self.state_machine.update(self.detected_gesture)

                if self.system_state=="ACTIVE":
                    if self.hold_progress==0.0:
                        if self.mode=="CURSOR":
                            self.eraser_cursor_pos=None
                            self._handle_cursor_mode(frame,landmarks,w,h)
                        elif self.mode=="PRESENTATION":
                            self.eraser_cursor_pos=None
                            self._handle_presentation_mode(frame,landmarks,w,h)
                        elif self.mode=="AIR_CANVAS":
                            self._handle_air_canvas_mode(frame,landmarks,w,h)
                else:
                    self.prev_draw_pt=None
                    self.eraser_cursor_pos=None
                    self.swipe_detector.reset()
            else:
                self.raw_gesture="None"
                self.detected_gesture="None"
                self.hold_progress=0.0
                self.prev_draw_pt=None
                self.eraser_cursor_pos=None
                self.smoother.reset()
                self.swipe_detector.reset()

            if self.hold_progress>0.0:
                bar_w=int(240*self.hold_progress)
                cv2.rectangle(frame,(20,h-45),(260,h-20),(40,40,40),-1)
                cv2.rectangle(frame,(20,h-45),(20+bar_w,h-20),(0,210,255),-1)
                cv2.putText(frame,"HOLD PEACE SIGN TO TOGGLE",(20,h-52),cv2.FONT_HERSHEY_SIMPLEX,0.55,(0,210,255),2)

            if time.time()<self.banner_until:
                cv2.putText(frame,self.banner_text,(20,45),cv2.FONT_HERSHEY_SIMPLEX,1.0,(0,255,150),3)

            curr_time=time.time()
            dt=curr_time-prev_time
            if dt>0:
                self.latency=round(dt*1000,1)
                self.fps=int(1.0/dt)
            prev_time=curr_time

            frame_rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
            image=Image.fromarray(frame_rgb)

            with self.lock:
                self.current_frame=image
                self.frame_id+=1

    def _handle_cursor_mode(self,frame,landmarks,w,h):
        index_up,middle_up,ring_up,pinky_up=FingerHelper.get_finger_states(landmarks)
        index_tip=landmarks.landmark[8]
        thumb_tip=landmarks.landmark[4]

        hand_size=max(0.05,MathHelper.calculate_distance(landmarks.landmark[0],landmarks.landmark[9]))
        left_ratio=MathHelper.calculate_distance(thumb_tip,index_tip)/hand_size

        is_left_pinching=(left_ratio<0.30)
        is_open_file=(index_up and pinky_up and not middle_up and not ring_up)
        self._map_to_screen(frame,landmarks,w,h,freeze=(is_left_pinching or is_open_file))

        if is_open_file:
            now=time.time()
            if not self.is_opening_file and (now-self.last_open_time)>=0.6:
                pyautogui.doubleClick()
                self.is_opening_file=True
                self.last_open_time=now
                self.banner_text="OPENING FILE"
                self.banner_until=now+0.8
                cv2.circle(frame,(int(index_tip.x*w),int(index_tip.y*h)),14,(255,0,255),-1)
        else:
            self.is_opening_file=False

        if not is_open_file:
            if left_ratio<0.22 and not self.is_left_clicking:
                pyautogui.click()
                self.is_left_clicking=True
                cv2.circle(frame,(int(index_tip.x*w),int(index_tip.y*h)),14,(0,255,0),-1)
            elif left_ratio>=0.30:
                self.is_left_clicking=False

    def _handle_presentation_mode(self,frame,landmarks,w,h):
        index_up,middle_up,ring_up,pinky_up=FingerHelper.get_finger_states(landmarks)
        is_open_palm=(index_up and middle_up and ring_up and pinky_up)

        if is_open_palm:
            palm_center=landmarks.landmark[9]
            swipe=self.swipe_detector.update(palm_center.x)
            if swipe=="RIGHT":
                pyautogui.press('right')
                self.banner_text="NEXT PAGE ->"
                self.banner_until=time.time()+1.0
            elif swipe=="LEFT":
                pyautogui.press('left')
                self.banner_text="<- PREV PAGE"
                self.banner_until=time.time()+1.0
        else:
            self.swipe_detector.reset()
            self._handle_cursor_mode(frame,landmarks,w,h)

    def _handle_air_canvas_mode(self,frame,landmarks,w,h):
        index_up,middle_up,ring_up,pinky_up=FingerHelper.get_finger_states(landmarks)
        index_tip=landmarks.landmark[8]
        thumb_tip=landmarks.landmark[4]
        hand_size=max(0.05,MathHelper.calculate_distance(landmarks.landmark[0],landmarks.landmark[9]))
        pinch_ratio=MathHelper.calculate_distance(thumb_tip,index_tip)/hand_size

        is_single_index=(index_up and not middle_up and not ring_up and not pinky_up and pinch_ratio>=0.32)
        is_spot_erasing=(index_up and middle_up and ring_up and not pinky_up)
        is_fist=(not index_up and not middle_up and not ring_up and not pinky_up)

        freeze_cursor=(not is_single_index and not is_spot_erasing and not is_fist and pinch_ratio<0.30)
        ix,iy=self._map_to_screen(frame,landmarks,w,h,freeze=freeze_cursor)

        if is_spot_erasing or (is_single_index and self.eraser_tool_active):
            self.prev_draw_pt=None
            self.fist_clear_start=None
            self.is_left_clicking=False
            with self.lock:
                self.erase_queue.append((ix,iy,self.eraser_radius))
                self.eraser_cursor_pos=(ix,iy,self.eraser_radius)
            cv2.circle(frame,(int(index_tip.x*w),int(index_tip.y*h)),14,(0,165,255),2)
        elif is_single_index:
            self.fist_clear_start=None
            self.is_left_clicking=False
            with self.lock:
                self.eraser_cursor_pos=None
                if self.prev_draw_pt is not None:
                    self.draw_queue.append((self.prev_draw_pt,(ix,iy),self.brush_hex))
            self.prev_draw_pt=(ix,iy)
            cv2.circle(frame,(int(index_tip.x*w),int(index_tip.y*h)),8,(0,210,255),-1)
        elif is_fist:
            self.prev_draw_pt=None
            with self.lock:
                self.eraser_cursor_pos=None
            if self.fist_clear_start is None:
                self.fist_clear_start=time.time()
            elif time.time()-self.fist_clear_start>=0.8:
                self.clear_canvas()
                self.fist_clear_start=None
                self.banner_text="CANVAS CLEARED"
                self.banner_until=time.time()+1.0
        else:
            self.prev_draw_pt=None
            self.fist_clear_start=None
            with self.lock:
                self.eraser_cursor_pos=None
            if pinch_ratio<0.22 and not self.is_left_clicking:
                pyautogui.click()
                self.is_left_clicking=True
                cv2.circle(frame,(int(index_tip.x*w),int(index_tip.y*h)),14,(0,255,0),-1)
            elif pinch_ratio>=0.30:
                self.is_left_clicking=False

    def get_latest_frame(self):
        with self.lock:
            return self.current_frame,self.frame_id

    def stop(self):
        self.running=False
        if hasattr(self,'thread'):
            self.thread.join()
        self.cap.release()