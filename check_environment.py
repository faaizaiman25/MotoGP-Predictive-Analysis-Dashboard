
import importlib

libraries = {
    "pandas": "pandas",
    "numpy": "numpy",
    "pyspark": "pyspark",
    "sqlalchemy": "sqlalchemy",
    "psycopg": "psycopg",
    "sklearn": "scikit-learn",
    "xgboost": "xgboost",
    "joblib": "joblib",
    "streamlit": "streamlit",
    "plotly": "plotly",
    "PIL": "pillow",
    "requests": "requests",
    "pyarrow": "pyarrow",
    "openpyxl": "openpyxl"
}

print("=" * 50)
print("MOTOGP FYP - ENVIRONMENT CHECK")
print("=" * 50)

success = 0
failed = []

for module, package in libraries.items():
    try:
        imported = importlib.import_module(module)
        version = getattr(imported, "__version__", "Installed")
        print(f"[OK] {package}: {version}")
        success += 1
    except Exception as error:
        print(f"[FAILED] {package}: {error}")
        failed.append(package)

print("=" * 50)
print(f"Successful: {success}/{len(libraries)}")
print(f"Failed: {len(failed)}")

if failed:
    print("Libraries requiring attention:", failed)
else:
    print("All libraries are working!")
