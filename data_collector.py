import cv2
import csv
import os
from vision_engine import HandTracker

CSV_FILE="gesture_dataset.csv"
BURST_TARGET=60

def init_csv():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE,mode='w',newline='') as file:
            writer=csv.writer(file)
            headers=['label']
            for i in range(1,43):
                headers.append(f'v{i}')
            writer.writerow(headers)

def main():
    init_csv()
    cap=cv2.VideoCapture(0)
    tracker=HandTracker()
    
    key_to_label={ord('f'):'Fist',ord('p'):'Open_Palm',ord('v'):'Peace_Sign'}
    counts={'Fist':0,'Open_Palm':0,'Peace_Sign':0}
    
    active_label=None
    burst_remaining=0

    while True:
        success,img=cap.read()
        if not success:
            break
            
        img=cv2.flip(img,1)
        img,_,norm_data=tracker.process_frame(img)
        
        if burst_remaining>0 and norm_data is not None:
            with open(CSV_FILE,mode='a',newline='') as file:
                csv.writer(file).writerow([active_label]+norm_data)
            counts[active_label]+=1
            burst_remaining-=1
            status_text=f"RECORDING {active_label}: {burst_remaining} left"
            color=(0,255,0)
        else:
            if burst_remaining==0:
                active_label=None
            status_text="[F] Fist  [P] Palm  [V] Peace (60/press)  [Q] Quit"
            color=(255,255,0)

        cv2.putText(img,status_text,(10,30),cv2.FONT_HERSHEY_SIMPLEX,0.6,color,2)
        cv2.putText(img,f"Fist:{counts['Fist']}  Palm:{counts['Open_Palm']}  Peace:{counts['Peace_Sign']}",(10,60),cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,255,255),2)
        cv2.imshow("Data Collector",img)
        
        key=cv2.waitKey(1)&0xFF
        if key==ord('q'):
            break
        elif key in key_to_label and burst_remaining==0:
            active_label=key_to_label[key]
            burst_remaining=BURST_TARGET

    cap.release()
    cv2.destroyAllWindows()

if __name__=="__main__":
    main()