"""Entrypoint for the GUI desktop banking application and PyInstaller builds."""

from banking.ui.app import launch_app


if __name__ == "__main__":
    launch_app()
