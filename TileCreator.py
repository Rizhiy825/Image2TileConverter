import logging
from pathlib import Path
from typing import List

from ConvertSingleImage2Seamless import (
    build_seamless_output_path,
    convert_image_to_seamless,
    validate_image_path as validate_source_image_path,
)
from RescaleSeamlessImage import rescale_image_to_pow2


SUPPORTED_EXTENSIONS = {".png", ".jpg"}
LOW_RES_MAX_SIDE = 128


def _is_supported_image(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS


def _collect_images(root_path: Path) -> List[Path]:
    if root_path.is_file():
        return [root_path]

    images: List[Path] = []
    for item in root_path.rglob("*"):
        if _is_supported_image(item):
            images.append(item)
    return sorted(images)


def _should_skip(path: Path) -> bool:
    return path.stem.lower().endswith("_seamless")


def _validate_input_path(target_path: Path) -> None:
    if not target_path.is_absolute():
        raise ValueError(f"Path is not absolute: {target_path}")
    if not target_path.exists():
        raise FileNotFoundError(f"Path not found: {target_path}")
    if not (target_path.is_file() or target_path.is_dir()):
        raise ValueError(f"Unsupported path type: {target_path}")


def _log_summary(
    total_found: int,
    skipped: int,
    succeeded: int,
    failed: int,
) -> None:
    logging.info(
        "Done. Found: %s, skipped: %s, succeeded: %s, failed: %s.",
        total_found,
        skipped,
        succeeded,
        failed,
    )


def _prompt_replace_originals() -> bool:
    try:
        while True:
            raw_answer = input("Replace original images? (yes/no): ").strip().strip('"')
            if not raw_answer:
                return False
            answer = raw_answer.lower()
            if answer in {"yes", "y", "да", "д"}:
                return True
            if answer in {"no", "n", "нет", "н"}:
                return False
            logging.warning("Unknown answer: %s (expected yes/no)", raw_answer)
    except EOFError:
        logging.warning("No answer provided. Defaulting to 'no'.")
        return False


def _get_image_size(path: Path) -> tuple[int, int]:
    try:
        from PIL import Image
    except Exception as exc:
        raise RuntimeError(f"Failed to import Pillow: {exc}") from exc

    with Image.open(path) as src_image:
        return src_image.size


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    try:
        raw_path = input("Enter absolute path to .png/.jpg file or folder: ").strip().strip('"')
    except EOFError:
        logging.error("No input provided. Tile creation aborted.")
        return 1

    if not raw_path:
        logging.error("Empty path provided. Tile creation aborted.")
        return 1

    target_path = Path(raw_path)
    try:
        _validate_input_path(target_path)
    except Exception as exc:
        logging.error(str(exc))
        return 1
    if target_path.is_file():
        try:
            validate_source_image_path(target_path, supported_extensions=SUPPORTED_EXTENSIONS)
        except Exception as exc:
            logging.error(str(exc))
            return 1

    replace_originals = _prompt_replace_originals()

    images = _collect_images(target_path)
    if not images:
        logging.warning("No .png or .jpg files found under: %s", target_path)
        return 0

    total_found = len(images)
    skipped = 0
    succeeded = 0
    failed = 0

    for index, source_path in enumerate(images, start=1):
        if _should_skip(source_path):
            skipped += 1
            logging.info("Skipping already seamless image (%s/%s): %s", index, total_found, source_path)
            continue

        try:
            validate_source_image_path(source_path, supported_extensions=SUPPORTED_EXTENSIONS)
        except Exception as exc:
            failed += 1
            logging.error("Invalid source image (%s/%s): %s (%s)", index, total_found, source_path, exc)
            continue

        try:
            width, height = _get_image_size(source_path)
        except Exception as exc:
            failed += 1
            logging.error("Failed to read image size (%s/%s): %s (%s)", index, total_found, source_path, exc)
            continue

        if max(width, height) <= LOW_RES_MAX_SIDE:
            skipped += 1
            logging.info(
                "Skipping low-resolution image (%s/%s): %s (size=%sx%s, max<=%s)",
                index,
                total_found,
                source_path,
                width,
                height,
                LOW_RES_MAX_SIDE,
            )
            continue

        output_path = source_path if replace_originals else build_seamless_output_path(source_path)
        logging.info("Processing (%s/%s): %s -> %s", index, total_found, source_path, output_path)

        if output_path.exists():
            logging.warning("Output file already exists and will be overwritten: %s", output_path)

        try:
            convert_image_to_seamless(source_path, output_path)
            did_rescale = rescale_image_to_pow2(
                output_path,
                output_path,
                copy_if_no_upscale=False,
            )
            if did_rescale:
                logging.info("Rescale applied: %s", output_path)
            else:
                logging.info("Rescale not needed: %s", output_path)
            logging.info("Saved seamless image: %s", output_path)
            succeeded += 1
        except Exception as exc:
            failed += 1
            logging.error("Processing failed for %s: %s", source_path, exc)

    _log_summary(total_found, skipped, succeeded, failed)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
