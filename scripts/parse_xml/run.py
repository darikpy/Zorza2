import asyncio
import sys

from app.db import implicit_session, init_sqlalchemy
from parser import parse_and_import_xml
from processors import (
    merge_identical_groups,
    split_specific_groups,
    merge_multi_class_lessons,
    rename_subjects_in_db
)


# Script is based on https://github.com/zorzalo3/zorza_scripts/ 

async def parse(filename: str = None):
    await init_sqlalchemy()
    # Executes the entire XML parsing and processing pipeline
    if not filename:
        if len(sys.argv) != 2:
            sys.exit("Usage: python run.py [file.xml]")
    
        filename = sys.argv[1]

    async with implicit_session() as session:
        async with session.begin():
            print("1. Parsing XML...")
            await parse_and_import_xml(filename, session)

            print("2. Merging identical groups...")
            await merge_identical_groups(session)

            print("3. Splitting specific groups (BO)...")
            await split_specific_groups(session)

            print("4. Merging multi-class lessons...")
            await merge_multi_class_lessons(session)

            print("5. Renaming subjects...")
            await rename_subjects_in_db(session)

            print("Pipeline completed successfully!")


if __name__ == "__main__":
    asyncio.run(parse())