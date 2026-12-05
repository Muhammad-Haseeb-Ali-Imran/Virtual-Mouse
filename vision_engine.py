import cv2
import mediapipe as mp
import numpy as np

class HandTracker:
    def __init__(self,static_image_mode=False,max_num_hands=2):
        self.mp_hands=mp.solutions.hands
        self.hands=self.mp_hands.Hands(
            static_image_mode=static_image_mode,
            max_num_hands=max_num_hands,
            model_complexity=0,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5
        )
        self.mp_draw=mp.solutions.drawing_utils

    def process_frame(self,frame,use_depth_filter=True):
        img_rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        img_rgb.flags.writeable=False
        results=self.hands.process(img_rgb)

        primary_hand_landmarks=None
        normalized_data=None

        if results.multi_hand_landmarks:
            if use_depth_filter:
                primary_hand_landmarks=self._get_primary_hand(results.multi_hand_landmarks,frame.shape)
            else:
                primary_hand_landmarks=results.multi_hand_landmarks[0]

            self.mp_draw.draw_landmarks(frame,primary_hand_landmarks,self.mp_hands.HAND_CONNECTIONS)
            normalized_data=self._normalize_landmarks(primary_hand_landmarks)

        return frame,primary_hand_landmarks,normalized_data

    def _get_primary_hand(self,multi_hand_landmarks,frame_shape):
        if len(multi_hand_landmarks)==1:
            return multi_hand_landmarks[0]

        max_area=0
        primary_hand=multi_hand_landmarks[0]
        h,w=frame_shape[0],frame_shape[1]

        for hand_landmarks in multi_hand_landmarks:
            x_min=w
            y_min=h
            x_max=0
            y_max=0
            for lm in hand_landmarks.landmark:
                x=lm.x*w
                y=lm.y*h
                if x<x_min:
                    x_min=x
                if x>x_max:
                    x_max=x
                if y<y_min:
                    y_min=y
                if y>y_max:
                    y_max=y

            area=(x_max-x_min)*(y_max-y_min)
            if area>max_area:
                max_area=area
                primary_hand=hand_landmarks

        return primary_hand

    def _normalize_landmarks(self,hand_landmarks):
        raw_coords=[[lm.x,lm.y] for lm in hand_landmarks.landmark]
        wrist_x=raw_coords[0][0]
        wrist_y=raw_coords[0][1]

        shifted_coords=[]
        for coord in raw_coords:
            shifted_coords.append(coord[0]-wrist_x)
            shifted_coords.append(coord[1]-wrist_y)

        max_val=max(abs(val) for val in shifted_coords)
        if max_val==0:
            return np.zeros(42).tolist()

        return [val/max_val for val in shifted_coords]