import math
import time
from collections import deque

class MathHelper:
    @staticmethod
    def calculate_distance(lm1,lm2):
        return math.hypot(lm2.x-lm1.x,lm2.y-lm1.y)

class FingerHelper:
    @staticmethod
    def get_finger_states(landmarks):
        lm=landmarks.landmark
        wrist=lm[0]
        index_up=MathHelper.calculate_distance(lm[8],wrist)>MathHelper.calculate_distance(lm[6],wrist)*1.08
        middle_up=MathHelper.calculate_distance(lm[12],wrist)>MathHelper.calculate_distance(lm[10],wrist)*1.08
        ring_up=MathHelper.calculate_distance(lm[16],wrist)>MathHelper.calculate_distance(lm[14],wrist)*1.08
        pinky_up=MathHelper.calculate_distance(lm[20],wrist)>MathHelper.calculate_distance(lm[18],wrist)*1.08
        return index_up,middle_up,ring_up,pinky_up

class EMASmoother:
    def __init__(self,smoothing=0.62,deadzone=3.5):
        self.smoothing=smoothing
        self.deadzone=deadzone
        self.prev_x=None
        self.prev_y=None

    def reset(self):
        self.prev_x=None
        self.prev_y=None

    def smooth(self,current_x,current_y):
        if self.prev_x is None or self.prev_y is None:
            self.prev_x=current_x
            self.prev_y=current_y
            return current_x,current_y

        dist=math.hypot(current_x-self.prev_x,current_y-self.prev_y)
        if dist<self.deadzone:
            return self.prev_x,self.prev_y

        base_alpha=max(0.08,1.0-self.smoothing)
        if dist>60.0:
            alpha=min(0.65,base_alpha+0.20)
        else:
            alpha=base_alpha

        smoothed_x=alpha*current_x+(1.0-alpha)*self.prev_x
        smoothed_y=alpha*current_y+(1.0-alpha)*self.prev_y

        self.prev_x=smoothed_x
        self.prev_y=smoothed_y
        return smoothed_x,smoothed_y

class StateMachine:
    def __init__(self,lock_time=2.0,cooldown=1.2):
        self.state="LOCKED"
        self.lock_time=lock_time
        self.cooldown=cooldown
        self.hold_start_time=None
        self.last_toggle_time=0.0

    def toggle_manual(self):
        if self.state=="LOCKED":
            self.state="ACTIVE"
        else:
            self.state="LOCKED"
        self.hold_start_time=None
        self.last_toggle_time=time.time()
        return self.state

    def update(self,detected_gesture):
        now=time.time()
        if now-self.last_toggle_time<self.cooldown:
            self.hold_start_time=None
            return self.state,0.0

        if detected_gesture=="Peace_Sign":
            if self.hold_start_time is None:
                self.hold_start_time=now
            elapsed=now-self.hold_start_time
            progress=min(1.0,elapsed/self.lock_time)
            if elapsed>=self.lock_time:
                if self.state=="LOCKED":
                    self.state="ACTIVE"
                else:
                    self.state="LOCKED"
                self.hold_start_time=None
                self.last_toggle_time=now
                return self.state,0.0
            return self.state,progress
        else:
            self.hold_start_time=None
            return self.state,0.0

class SwipeDetector:
    def __init__(self,threshold=0.16,cooldown=0.85):
        self.history=deque(maxlen=6)
        self.threshold=threshold
        self.cooldown=cooldown
        self.last_swipe_time=0.0

    def reset(self):
        self.history.clear()

    def update(self,x_pos):
        now=time.time()
        if now-self.last_swipe_time<self.cooldown:
            self.history.clear()
            return None

        self.history.append(x_pos)
        if len(self.history)<6:
            return None

        dx=self.history[-1]-self.history[0]
        if dx>self.threshold:
            self.last_swipe_time=now
            self.history.clear()
            return "RIGHT"
        elif dx<-self.threshold:
            self.last_swipe_time=now
            self.history.clear()
            return "LEFT"
        return None