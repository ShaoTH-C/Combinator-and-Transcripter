import sys
import traceback
import os

# Fix duplicate OpenMP runtime crash (Anaconda + CTranslate2 both ship libiomp5md.dll)
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"


def main():
    try:
        from src.app import create_app
        window = create_app()
        window.mainloop()
    except Exception:
        # Write crash log so errors aren't lost when running with pythonw
        log_path = os.path.join(os.path.dirname(__file__), "crash.log")
        with open(log_path, "w", encoding="utf-8") as f:
            traceback.print_exc(file=f)
        # Also try to show a messagebox
        try:
            from tkinter import messagebox, Tk
            root = Tk()
            root.withdraw()
            messagebox.showerror(
                "Crash",
                f"The app crashed. Details saved to:\n{log_path}\n\n{traceback.format_exc()}"
            )
            root.destroy()
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
