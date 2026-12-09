
from pathlib import Path

BASE_DIR = Path(__file__).parent

notebooks_dir = BASE_DIR / "notebooks"
notebooks_dir.mkdir(exist_ok=True)

notebook_files = [
    "01_data_understanding.ipynb",
    "02_data_cleaning.ipynb",
    "03_exploratory_data_analysis.ipynb",
    "04_feature_engineering.ipynb",
    "05_machine_learning.ipynb"
]

for filename in notebook_files:
    filepath = notebooks_dir / filename

    if not filepath.exists():
        filepath.write_text("", encoding="utf-8")
        print(f"[CREATED] {filename}")
    else:
        print(f"[EXISTS] {filename}")

print("\nJupyter notebook folder setup completed!")
