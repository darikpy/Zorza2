import argparse
import asyncio
import getpass
import importlib
import os
import sys
from pathlib import Path

from alembic import command as alembic_command
from alembic.config import Config

from app.core import hash_password, Uvicorn
from app.db import Admin as AdminModel
from app.db import init_sqlalchemy, implicit_session
from app.services import AdminDB
from scripts.migrate_database import run_migration
from scripts.parser import main as parse_zorza_site, parse_substitutions


async def create_admin():
    print("\n--- Create New Administrator ---")
    username = input("Username (login): ")
    email = input("Email: ")
    password = getpass.getpass("Password: ")

    confirm_password = getpass.getpass("Confirm your password: ")

    if password != confirm_password:
        print("\n[Error] Passwords do not match!")
        return
    
    await init_sqlalchemy()

    password_hash = hash_password(password)
    try:
        await AdminDB.add_admin(AdminModel(name=username, email=email, password=password_hash))
        print(f"\n[Success] Admin '{username}' created successfully!")
    except Exception as e:
        print(f"\n[Error] Failed to create admin: {e}")
        return

async def create_teacher_admin():
    print("\n--- Create New Teacher Admin ---")
    username = input("Username (login): ")
    email = input("Email: ")
    password = getpass.getpass("Password: ")

    confirm_password = getpass.getpass("Confirm password: ")

    if password != confirm_password:
        print("\n[Error] Passwords do not match!")
        return

    await init_sqlalchemy()

    password_hash = hash_password(password)
    try:
        await AdminDB.add_admin(AdminModel(name=username, email=email, password=password_hash, role="teacher"))
        print(f"\n[Success] Teacher '{username}' created successfully!")
    except Exception as e:
        print(f"\n[Error] Failed to create admin: {e}")
        return

async def delete_admin():
    print("\n--- Delete Administrator ---")
    admin_id = input("Admin ID to delete: ")
    if not admin_id.isdigit():
        print("\n[Error] Admin ID must be a number!")
        return
    
    await init_sqlalchemy()

    try:
        await AdminDB.delete_admin(int(admin_id))
        print(f"\n[Success] Admin with ID '{admin_id}' deleted successfully!")
    except Exception as e:
        print(f"\n[Error] Failed to delete admin: {e}")
        return

async def import_csv(filepath: str):
    print(f"\n--- Import CSV Substitutions: {filepath} ---")

    if not os.path.exists(filepath):
        print(f"\n[Error] File not found: {filepath}")
        return

    await init_sqlalchemy()

    from scripts.parse_csv.parser import import_substitutions_from_csv
    try:
        success = await import_substitutions_from_csv(filepath)
        if success:
            print("\n[Success] CSV substitutions imported successfully!")
        else:
            print("\n[Error] CSV import failed (file not found or empty).")
    except Exception as e:
        print(f"\n[Error] Import failed: {e}")


async def import_xml(filepath: str):
    print(f"\n--- Import XML Timetable: {filepath} ---")

    if not os.path.exists(filepath):
        print(f"\n[Error] File not found: {filepath}")
        return

    scripts_dir = str(Path(__file__).resolve().parent / "scripts" / "parse_xml")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)

    await init_sqlalchemy()

    parser_mod = importlib.import_module("parser")
    processors_mod = importlib.import_module("processors")

    try:
        async with implicit_session() as session:
            async with session.begin():
                print("1. Parsing XML...")
                await parser_mod.parse_and_import_xml(filepath, session)

                print("2. Merging identical groups...")
                await processors_mod.merge_identical_groups(session)

                print("3. Splitting specific groups (BO)...")
                await processors_mod.split_specific_groups(session)

                print("4. Merging multi-class lessons...")
                await processors_mod.merge_multi_class_lessons(session)

                print("5. Renaming subjects...")
                await processors_mod.rename_subjects_in_db(session)

        print("\n[Success] XML imported successfully!")
    except Exception as e:
        print(f"\n[Error] Import failed: {e}")


def migrate():
    """Run Alembic migrations (upgrade to head). Creates the DB file and all tables if they don't exist."""
    print("\n--- Running database migrations ---")
    alembic_cfg = Config(str(Path(__file__).resolve().parent / "alembic.ini"))
    try:
        alembic_command.upgrade(alembic_cfg, "head")
        print("[Success] Database is up to date.")
    except Exception as e:
        print(f"[Error] Migration failed: {e}")
        sys.exit(1)

def runserver(port: int = Uvicorn.PORT):
    """Start the FastAPI server."""
    print("\n--- Starting FastAPI server ---")
    from run import main as start_server
    
    start_server(port=port)

async def show_admins():
    print("\n--- Existing Administrators ---")
    await init_sqlalchemy()

    try:
        admins = await AdminDB.get_all_admins()
        if not admins:
            print("\n[Info] No administrators found.")
            return
        
        for admin in admins:
            print(f"ID: {admin.id} | Username: {admin.name} | Email: {admin.email}")
    except Exception as e:
        print(f"\n[Error] Failed to retrieve admins: {e}")
        return

def main():
    if not os.path.exists(".env"):
        print("\n[Warning] .env file not found. Make sure to create one with the necessary configuration variables.")
    
    parser = argparse.ArgumentParser(description="Management script for admin users.")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    subparsers.add_parser("createadmin", help="Create a new admin user")

    subparsers.add_parser("createteacheradmin", help="Create a new teacher admin user")

    subparsers.add_parser("deleteadmin", help="Delete an existing admin user")

    subparsers.add_parser("showadmins", help="Show all existing admin users")

    import_xml_parser = subparsers.add_parser("importxml", help="Import timetable from an ASC XML file")
    import_xml_parser.add_argument("file", help="Path to the XML file")

    import_csv_parser = subparsers.add_parser("importcsv", help="Import substitutions from a CSV file")
    import_csv_parser.add_argument("file", help="Path to the CSV file")

    subparsers.add_parser("migrate", help="Create the database and apply all pending Alembic migrations")

    runserver_parser = subparsers.add_parser("runserver", help="Start the FastAPI server")

    runserver_parser.add_argument(
        "port",
        type=int,
        nargs='?',
        default=Uvicorn.PORT,
        help=f"Port to run the server on (default: {Uvicorn.PORT})"
    )
    
    migrate_from_old_database_parser = subparsers.add_parser("importdatabase", help="Migrate data from the old SQLite database to the new one")
    migrate_from_old_database_parser.add_argument("old_db_path", help="Path to the old SQLite database file. (e.g. db.sqlite3)")
    
    subparsers.add_parser("parsezorzasite", help="Parse zorza.lo3.wroc.pl and import data into the new database")
    
    subparsers.add_parser("parsesubstitutions", help="Parse substitutions from zorza.lo3.wroc.pl and import into the new database")

    args = parser.parse_args()

    if args.command == "migrate":
        migrate()
    elif args.command in ["createsuperuser", "createadmin"]:
        asyncio.run(create_admin())
    elif args.command == "createteacheradmin":
        asyncio.run(create_teacher_admin())
    elif args.command == "deleteadmin":
        asyncio.run(delete_admin())
    elif args.command == "showadmins":
        asyncio.run(show_admins())
    elif args.command == "importxml":
        asyncio.run(import_xml(args.file))
    elif args.command == "importcsv":
        asyncio.run(import_csv(args.file))
    elif args.command == "runserver":
        runserver(args.port)
    elif args.command == "importdatabase":
        asyncio.run(run_migration(args.old_db_path))
    elif args.command == "parsezorzasite":
        asyncio.run(parse_zorza_site())
    elif args.command == "parsesubstitutions":
        asyncio.run(parse_substitutions())
    else:
        parser.print_help()


if __name__ == "__main__":
    main()