"""Start the app. Works on Windows, macOS and Linux:

    python run.py          (python3 run.py on a Mac)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from student_organizer.app import main  # noqa: E402

if __name__ == "__main__":
    main()
