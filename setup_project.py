
from pathlib import Path

PROJECT = Path(__file__).parent

folders = [
    "data/raw",
    "data/processed",
    "data/model_ready",
    "database/schema",
    "database/erd",
    "etl",
    "hive",
    "hdfs",
    "machine_learning/models",
    "machine_learning/evaluation",
    "dashboard/pages",
    "dashboard/assets",
    "dashboard/components",
    "documentation",
    "scripts",
]

for folder in folders:
    (PROJECT / folder).mkdir(parents=True, exist_ok=True)

requirements = """
pandas
numpy
pyspark
sqlalchemy
psycopg[binary]
scikit-learn
xgboost
joblib
streamlit
plotly
pillow
requests
pyarrow
openpyxl
"""

(PROJECT / "requirements.txt").write_text(
    requirements.strip() + "\n",
    encoding="utf-8"
)

(PROJECT / "README.md").write_text(
    "# MotoGP Big Data FYP\n\n"
    "Development of a Predictive Analysis Dashboard "
    "for MotoGP Sports Performance and Race Outcome Prediction.\n",
    encoding="utf-8"
)

print("Project structure created successfully!")

for folder in folders:
    print(f"[OK] {folder}")

print("[OK] requirements.txt")
print("[OK] README.md")
