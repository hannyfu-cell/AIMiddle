
from pathlib import Path
import shutil


def migrate_templates():

    directory = Path("game/digit_templates")

    characters = [
        "0", "1", "2", "3", "4",
        "5", "6", "7", "8", "9",
        "comma", "minus"
    ]

    for character in characters:

        source = directory / f"{character}.png"

        target_directory = directory / character

        target_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        target = (
            target_directory / "template_001.png"
        )

        if target.exists():
            print(f"Already migrated: {character}")
            continue

        if not source.exists():
            print(f"Missing template: {character}")
            continue

        shutil.copy2(source, target)

        print(f"Migrated: {character}")

    print("\nMigration completed!")


if __name__ == "__main__":
    migrate_templates()
