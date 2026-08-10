"""Provision users without exposing public registration endpoints."""

import argparse
import getpass
import json
import uuid
from datetime import datetime, timezone

from backend.database import database
from backend.repositories import UsersRepository
from backend.security import hash_password


def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")


def main():
    parser=argparse.ArgumentParser(description="Manage Sudi users")
    sub=parser.add_subparsers(dest="command",required=True)
    create=sub.add_parser("create");create.add_argument("username");create.add_argument("--email",default="");create.add_argument("--role",choices=("admin","user"),default="user");create.add_argument("--points",type=int,default=0)
    password=sub.add_parser("set-password");password.add_argument("identity")
    args=parser.parse_args();repository=UsersRepository(database);secret=getpass.getpass("Password: ")
    if args.command=="create":
        if repository.get_by_identity(args.username): raise SystemExit("User already exists")
        user=repository.create({"id":uuid.uuid4().hex,"username":args.username,"email":args.email,"password_hash":hash_password(secret),"role":args.role,"points":args.points,"created_time":now()})
        print(json.dumps({key:user[key] for key in ("id","username","email","role","points")},ensure_ascii=False))
    else:
        user=repository.get_by_identity(args.identity)
        if not user: raise SystemExit("User not found")
        repository.update_password(user["id"],hash_password(secret));repository.revoke_user_sessions(user["id"]);print("Password updated; existing sessions revoked")


if __name__=="__main__": main()
