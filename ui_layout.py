import tkinter as tk
import customtkinter as ctk
from PIL import Image,ImageTk

def hex_to_rgb(hex_code):
    hex_code=hex_code.lstrip('#')
    return tuple(int(hex_code[i:i+2],16) for i in (0,2,4))

class VirtualMouseUI(ctk.CTkFrame):
    def __init__(self,master,camera_engine):
        super().__init__(master,fg_color="transparent")
        self.master=master
        self.camera=camera_engine
        self.last_frame_id=-1
        self.current_ctk_image=None
        self.bg_photo=None
        self.whiteboard_on=False

        self.bg_canvas=ctk.CTkCanvas(self,highlightthickness=0)
        self.bg_canvas.place(relwidth=1,relheight=1)
        self.bind("<Configure>",self.draw_gradient)

        self.grid_rowconfigure(0,weight=1)
        self.grid_columnconfigure(1,weight=1)

        self.build_overlay()
        self.build_sidebar()
        self.build_camera_view()
        self.build_settings_panel()
        self.update_video_feed()

    def build_overlay(self):
        self.trans_color="#000001"
        self.overlay=tk.Toplevel(self.master)
        self.overlay.overrideredirect(True)
        self.overlay.attributes("-topmost",True)
        self.overlay.geometry(f"{self.camera.screen_w}x{self.camera.screen_h}+0+0")
        self.overlay.config(bg=self.trans_color)
        try:
            self.overlay.attributes("-transparentcolor",self.trans_color)
        except Exception:
            pass

        self.overlay.bind("<Escape>",lambda e:self.minimize_whiteboard())

        self.draw_canvas=tk.Canvas(self.overlay,bg=self.trans_color,highlightthickness=0)
        self.draw_canvas.pack(fill="both",expand=True)

        self.toolbar=tk.Frame(self.overlay,bg="#11111A",padx=10,pady=6,highlightthickness=1,highlightbackground="#00D2FF")
        self.toolbar.place(relx=0.5,y=12,anchor="n")

        colors=[("#00D2FF","Cyan"),("#E94560","Red"),("#10B981","Green"),("#FACC15","Yellow"),("#11111A","Black")]
        for hex_c,_ in colors:
            tk.Button(self.toolbar,bg=hex_c,width=3,height=1,relief="flat",command=lambda c=hex_c:self.camera.set_brush_color(c)).pack(side="left",padx=3)

        tk.Button(self.toolbar,text="Eraser",bg="#3B82F6",fg="#FFFFFF",relief="flat",padx=10,command=lambda:self.camera.set_eraser_tool(True)).pack(side="left",padx=(10,4))
        tk.Button(self.toolbar,text="Clear",bg="#1F1F33",fg="#FFFFFF",relief="flat",padx=10,command=self.camera.clear_canvas).pack(side="left",padx=4)
        tk.Button(self.toolbar,text="Minimize",bg="#F59E0B",fg="#000000",relief="flat",padx=10,command=self.minimize_whiteboard).pack(side="left",padx=4)
        tk.Button(self.toolbar,text="Exit",bg="#E94560",fg="#FFFFFF",relief="flat",padx=10,command=lambda:self.switch_mode("CURSOR")).pack(side="left",padx=4)

        self.overlay.withdraw()

    def minimize_whiteboard(self):
        if self.whiteboard_on:
            self.toggle_whiteboard()
        self.overlay.withdraw()

    def toggle_whiteboard(self):
        self.whiteboard_on=not self.whiteboard_on
        if self.whiteboard_on:
            if self.camera.mode!="AIR_CANVAS":
                self.switch_mode("AIR_CANVAS")
            self.overlay.deiconify()
            self.draw_canvas.config(bg="#FFFFFF")
            self.overlay.config(bg="#FFFFFF")
            self.btn_whiteboard.configure(text="Whiteboard: ON",fg_color="#10B981",hover_color="#059669")
        else:
            self.draw_canvas.config(bg=self.trans_color)
            self.overlay.config(bg=self.trans_color)
            self.btn_whiteboard.configure(text="Whiteboard: OFF",fg_color="#1F1F33",hover_color="#303050")

    def draw_gradient(self,event=None):
        width=self.winfo_width()
        height=self.winfo_height()
        if width<=1 or height<=1:
            return

        c1=hex_to_rgb("#0F0C29")
        c2=hex_to_rgb("#24243E")
        grad=Image.new("RGB",(1,height))
        pixels=[]
        for y in range(height):
            t=y/float(height)
            r=int(c1[0]+(c2[0]-c1[0])*t)
            g=int(c1[1]+(c2[1]-c1[1])*t)
            b=int(c1[2]+(c2[2]-c1[2])*t)
            pixels.append((r,g,b))
        grad.putdata(pixels)
        grad=grad.resize((width,height),Image.NEAREST)

        self.bg_photo=ImageTk.PhotoImage(grad)
        self.bg_canvas.delete("gradient")
        self.bg_canvas.create_image(0,0,anchor="nw",image=self.bg_photo,tags="gradient")

    def build_sidebar(self):
        self.sidebar=ctk.CTkFrame(self,width=220,corner_radius=0,fg_color="#11111A",bg_color="transparent")
        self.sidebar.grid(row=0,column=0,sticky="nsew")
        self.sidebar.grid_rowconfigure(10,weight=1)

        ctk.CTkLabel(self.sidebar,text="MODES & FUNCTIONS",font=ctk.CTkFont(size=12,weight="bold"),text_color="#A0A0B0").grid(row=0,column=0,padx=20,pady=(20,10),sticky="w")

        self.btn_cursor=ctk.CTkButton(self.sidebar,text="Cursor Tracking",command=lambda:self.switch_mode("CURSOR"),fg_color="#00D2FF",text_color="#000000",hover_color="#00A8CC",font=ctk.CTkFont(weight="bold"))
        self.btn_cursor.grid(row=1,column=0,padx=20,pady=8,sticky="ew")

        self.btn_presentation=ctk.CTkButton(self.sidebar,text="Presentation Mode",command=lambda:self.switch_mode("PRESENTATION"),fg_color="transparent",text_color="#FFFFFF",hover_color="#1F1F33",border_width=1,border_color="#303050")
        self.btn_presentation.grid(row=2,column=0,padx=20,pady=8,sticky="ew")

        self.btn_aircanvas=ctk.CTkButton(self.sidebar,text="Air-Canvas",command=lambda:self.switch_mode("AIR_CANVAS"),fg_color="transparent",text_color="#FFFFFF",hover_color="#1F1F33",border_width=1,border_color="#303050")
        self.btn_aircanvas.grid(row=3,column=0,padx=20,pady=8,sticky="ew")

        ctk.CTkLabel(self.sidebar,text="AIR-CANVAS TOOLS",font=ctk.CTkFont(size=12,weight="bold"),text_color="#A0A0B0").grid(row=4,column=0,padx=20,pady=(20,8),sticky="w")

        color_frame=ctk.CTkFrame(self.sidebar,fg_color="transparent")
        color_frame.grid(row=5,column=0,padx=20,pady=5,sticky="ew")
        ctk.CTkButton(color_frame,text="",width=32,height=28,fg_color="#00D2FF",hover_color="#00A8CC",command=lambda:self.camera.set_brush_color("#00D2FF")).pack(side="left",padx=3)
        ctk.CTkButton(color_frame,text="",width=32,height=28,fg_color="#E94560",hover_color="#C83B52",command=lambda:self.camera.set_brush_color("#E94560")).pack(side="left",padx=3)
        ctk.CTkButton(color_frame,text="",width=32,height=28,fg_color="#10B981",hover_color="#059669",command=lambda:self.camera.set_brush_color("#10B981")).pack(side="left",padx=3)
        ctk.CTkButton(color_frame,text="",width=32,height=28,fg_color="#FACC15",hover_color="#CA8A04",command=lambda:self.camera.set_brush_color("#FACC15")).pack(side="left",padx=3)

        self.btn_eraser=ctk.CTkButton(self.sidebar,text="Spot Eraser Tool",command=lambda:self.camera.set_eraser_tool(True),fg_color="#3B82F6",hover_color="#2563EB",text_color="#FFFFFF")
        self.btn_eraser.grid(row=6,column=0,padx=20,pady=(8,4),sticky="ew")

        self.btn_whiteboard=ctk.CTkButton(self.sidebar,text="Whiteboard: OFF",command=self.toggle_whiteboard,fg_color="#1F1F33",hover_color="#303050",text_color="#FFFFFF")
        self.btn_whiteboard.grid(row=7,column=0,padx=20,pady=4,sticky="ew")

        self.btn_clear=ctk.CTkButton(self.sidebar,text="Clear Canvas",command=self.camera.clear_canvas,fg_color="#1F1F33",hover_color="#303050",text_color="#FFFFFF")
        self.btn_clear.grid(row=8,column=0,padx=20,pady=(4,10),sticky="ew")

        guide_text="Peace (2s): Lock/Unlock\nPoint + Pinch: Click\nOpen Palm Swipe: PDF/Slides\n1 Finger: Draw\n3 Fingers: Spot Erase\nFist (0.8s): Clear All"
        ctk.CTkLabel(self.sidebar,text=guide_text,justify="left",font=ctk.CTkFont(size=11),text_color="#9CA3AF").grid(row=9,column=0,padx=20,pady=(10,10),sticky="w")

    def switch_mode(self,mode):
        self.camera.set_mode(mode)
        if mode=="AIR_CANVAS":
            self.overlay.deiconify()
        else:
            if self.whiteboard_on:
                self.whiteboard_on=False
                self.draw_canvas.config(bg=self.trans_color)
                self.overlay.config(bg=self.trans_color)
                self.btn_whiteboard.configure(text="Whiteboard: OFF",fg_color="#1F1F33",hover_color="#303050")
            self.overlay.withdraw()

        buttons={
            "CURSOR":self.btn_cursor,
            "PRESENTATION":self.btn_presentation,
            "AIR_CANVAS":self.btn_aircanvas
        }
        for key,btn in buttons.items():
            if key==mode:
                btn.configure(fg_color="#00D2FF",text_color="#000000",hover_color="#00A8CC",border_width=0)
            else:
                btn.configure(fg_color="transparent",text_color="#FFFFFF",hover_color="#1F1F33",border_width=1,border_color="#303050")

    def build_camera_view(self):
        self.main_view=ctk.CTkFrame(self,corner_radius=8,fg_color="transparent")
        self.main_view.grid(row=0,column=1,padx=20,pady=20,sticky="nsew")
        self.main_view.grid_rowconfigure(1,weight=1)
        self.main_view.grid_columnconfigure(0,weight=1)

        ctk.CTkLabel(self.main_view,text="CAMERA FEED - LIVE",font=ctk.CTkFont(size=14,weight="bold"),text_color="#FFFFFF").grid(row=0,column=0,padx=20,pady=15,sticky="w")
        self.video_label=ctk.CTkLabel(self.main_view,text="",fg_color="#11111A",corner_radius=10)
        self.video_label.grid(row=1,column=0,padx=20,pady=5,sticky="nsew")
        self.metrics_label=ctk.CTkLabel(self.main_view,text="FPS: 0  |  Latency: 0 ms",text_color="#00D2FF",font=ctk.CTkFont(size=12,weight="bold"))
        self.metrics_label.grid(row=2,column=0,padx=20,pady=10,sticky="w")

    def build_settings_panel(self):
        self.settings_panel=ctk.CTkFrame(self,width=260,corner_radius=12,fg_color="#11111A",bg_color="transparent")
        self.settings_panel.grid(row=0,column=2,padx=(0,20),pady=20,sticky="nsew")

        ctk.CTkLabel(self.settings_panel,text="STATUS & CONTROL",font=ctk.CTkFont(size=12,weight="bold"),text_color="#A0A0B0").grid(row=0,column=0,padx=20,pady=(20,10),sticky="w")
        self.status_btn=ctk.CTkButton(self.settings_panel,text="LOCKED (Peace 2s to Unlock)",command=self.camera.toggle_lock,fg_color="#E94560",hover_color="#C83B52",text_color="#FFFFFF",font=ctk.CTkFont(weight="bold"))
        self.status_btn.grid(row=1,column=0,padx=20,pady=10,sticky="ew")

        ctk.CTkLabel(self.settings_panel,text="SENSITIVITY & SMOOTHING",font=ctk.CTkFont(size=12,weight="bold"),text_color="#A0A0B0").grid(row=2,column=0,padx=20,pady=(30,10),sticky="w")

        ctk.CTkLabel(self.settings_panel,text="Smoothing (Higher = Steadier)",text_color="#FFFFFF").grid(row=3,column=0,padx=20,sticky="w")
        self.slider_ema=ctk.CTkSlider(self.settings_panel,from_=0.1,to=0.88,number_of_steps=78,command=self.camera.set_ema_smoothing,button_color="#00D2FF",button_hover_color="#00A8CC",progress_color="#00D2FF")
        self.slider_ema.set(0.65)
        self.slider_ema.grid(row=4,column=0,padx=20,pady=(0,15),sticky="ew")

        ctk.CTkLabel(self.settings_panel,text="Cursor Speed",text_color="#FFFFFF").grid(row=5,column=0,padx=20,sticky="w")
        self.slider_speed=ctk.CTkSlider(self.settings_panel,from_=0.5,to=1.8,number_of_steps=65,command=self.camera.set_cursor_speed,button_color="#00D2FF",button_hover_color="#00A8CC",progress_color="#00D2FF")
        self.slider_speed.set(1.0)
        self.slider_speed.grid(row=6,column=0,padx=20,pady=(0,15),sticky="ew")

        def toggle_depth_filter():
            self.camera.set_depth_filter(self.depth_filter_switch.get()==1)

        self.depth_filter_switch=ctk.CTkSwitch(self.settings_panel,text="Primary User Depth Filter",command=toggle_depth_filter,text_color="#FFFFFF",progress_color="#00D2FF",button_color="#FFFFFF",button_hover_color="#E0E0E0")
        self.depth_filter_switch.select()
        self.depth_filter_switch.grid(row=7,column=0,padx=20,pady=25,sticky="w")

    def update_video_feed(self):
        cmds,erases,eraser_pos,clear_flag=self.camera.get_draw_commands()
        if clear_flag:
            self.draw_canvas.delete("all")
        for p1,p2,color in cmds:
            self.draw_canvas.create_line(p1[0],p1[1],p2[0],p2[1],fill=color,width=5,capstyle=tk.ROUND,smooth=True,tags="stroke")

        for ex,ey,er in erases:
            hit_items=self.draw_canvas.find_overlapping(ex-er,ey-er,ex+er,ey+er)
            for item in hit_items:
                if "stroke" in self.draw_canvas.gettags(item):
                    self.draw_canvas.delete(item)

        self.draw_canvas.delete("eraser_ring")
        if eraser_pos is not None:
            ex,ey,er=eraser_pos
            self.draw_canvas.create_oval(ex-er,ey-er,ex+er,ey+er,outline="#F59E0B",width=2,tags="eraser_ring")

        frame,frame_id=self.camera.get_latest_frame()
        if frame is not None and frame_id!=self.last_frame_id:
            self.last_frame_id=frame_id
            self.current_ctk_image=ctk.CTkImage(light_image=frame,dark_image=frame,size=(640,480))
            self.video_label.configure(image=self.current_ctk_image)
            self.metrics_label.configure(text=f"Mode: {self.camera.mode}  |  FPS: {self.camera.fps}  |  Latency: {self.camera.latency} ms  |  Gesture: {self.camera.detected_gesture}")

            if self.camera.system_state=="ACTIVE":
                self.status_btn.configure(text="ACTIVE (Peace 2s to Lock)",fg_color="#10B981",hover_color="#059669")
            else:
                self.status_btn.configure(text="LOCKED (Peace 2s to Unlock)",fg_color="#E94560",hover_color="#C83B52")

        self.after(15,self.update_video_feed)