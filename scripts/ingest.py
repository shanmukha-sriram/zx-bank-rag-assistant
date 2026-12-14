from dotenv import load_dotenv

from app.core.logging import configure_logging
from app.ingestion.pipeline import build_index


def main():
    load_dotenv()
    configure_logging()
    print(f"Index rebuilt: {build_index()} chunks stored.")


if __name__ == "__main__":
    main()
