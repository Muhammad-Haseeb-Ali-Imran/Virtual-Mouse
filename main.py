import customtkinter as ctk
from camera_engine import CameraEngine
from ui_layout import VirtualMouseUI

def main():
    ctk.set_appearance_mode("Dark")
    
    # Initialize the main window
    app = ctk.CTk()
    app.title("Touchless Virtual Mouse v1.0")
    app.geometry("1100x650")
    app.minsize(900, 500)
    
    # Initialize Backend Camera Thread
    camera = CameraEngine(camera_index=0)
    camera.start()

    # Initialize Frontend UI and inject the camera
    ui = VirtualMouseUI(master=app, camera_engine=camera)
    ui.pack(fill="both", expand=True)

    def on_closing():
        camera.stop()
        app.destroy()

    app.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Run the application loop
    app.mainloop()

if __name__ == "__main__":
    main()