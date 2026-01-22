import logging
from pathlib import Path
from typing import Iterable


SUPPORTED_EXTENSIONS = {".png", ".jpg"}
DEFAULT_OVERLAP = 0.1


def validate_image_path(source_path: Path, supported_extensions: Iterable[str] = SUPPORTED_EXTENSIONS) -> None:
    if not source_path.is_absolute():
        raise ValueError(f"Path is not absolute: {source_path}")

    if not source_path.exists() or not source_path.is_file():
        raise FileNotFoundError(f"File not found: {source_path}")

    if source_path.suffix.lower() not in supported_extensions:
        raise ValueError(
            f"Unsupported file extension: {source_path.suffix} (expected .png or .jpg)"
        )


def build_seamless_output_path(source_path: Path) -> Path:
    return source_path.with_name(f"{source_path.stem}_seamless{source_path.suffix}")


def convert_image_to_seamless(
    source_path: Path,
    output_path: Path,
    overlap: float = DEFAULT_OVERLAP,
) -> None:
    validate_image_path(source_path)

    if not output_path.is_absolute():
        raise ValueError(f"Output path is not absolute: {output_path}")

    if output_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported output extension: {output_path.suffix} (expected .png or .jpg)"
        )

    if not output_path.parent.exists():
        raise FileNotFoundError(f"Output directory not found: {output_path.parent}")

    try:
        from PIL import Image
        from img2texture import image_to_seamless
    except Exception as exc:
        raise RuntimeError(f"Failed to import dependencies: {exc}") from exc

    with Image.open(source_path) as src_image:
        result_image = image_to_seamless(src_image, overlap=overlap)
        result_image.save(output_path)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    try:
        raw_path = input("Enter absolute path to .png or .jpg file: ").strip().strip('"')
    except EOFError:
        logging.error("No input provided. Conversion aborted.")
        return 1

    if not raw_path:
        logging.error("Empty path provided. Conversion aborted.")
        return 1

    source_path = Path(raw_path)
    try:
        validate_image_path(source_path)
    except Exception as exc:
        logging.error(str(exc))
        return 1

    output_path = build_seamless_output_path(source_path)

    logging.info("Source file: %s", source_path)
    logging.info("Output file: %s", output_path)
    if output_path.exists():
        logging.warning("Output file already exists and will be overwritten.")

    try:
        convert_image_to_seamless(source_path, output_path, overlap=DEFAULT_OVERLAP)
    except Exception as exc:
        logging.error("Conversion failed: %s", exc)
        return 1

    logging.info("Conversion succeeded. Saved: %s", output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
