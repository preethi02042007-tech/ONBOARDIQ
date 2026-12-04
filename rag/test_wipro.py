
from pathlib import Path

from rag.rag_pipeline import ingest_policy_pdf


PDF_PATH = (
    Path(__file__).resolve().parent.parent
    / "sample_data"
    / "Wipro_Sustainability_Report.pdf"
)


if __name__ == "__main__":
    print("=" * 50)
    print("       ONBOARDIQ - WIPRO PDF INGESTION")
    print("=" * 50)

    if not PDF_PATH.exists():
        raise FileNotFoundError(
            f"Wipro PDF not found: {PDF_PATH}"
        )

    result = ingest_policy_pdf(
        str(PDF_PATH),
        source_name="Wipro_Sustainability_Report.pdf"
    )

    print("\nINGESTION RESULT")
    print("-" * 50)

    for key, value in result.items():
        print(f"{key}: {value}")

    print("\nWIPRO PDF INGESTION COMPLETED")
