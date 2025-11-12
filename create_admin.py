#!/usr/bin/env python
"""Create or promote a user to admin.

Usage:
  python create_admin.py --email admin@example.com --name Admin --password secret
Or omit --password to be prompted securely.
"""
import argparse
import getpass
import sys

from app import create_app
from models import db, User
from werkzeug.security import generate_password_hash


def main():
    parser = argparse.ArgumentParser(description='Create or promote an admin user')
    parser.add_argument('--email', required=True, help='Admin email')
    parser.add_argument('--name', default='Admin', help='Full name')
    parser.add_argument('--password', help='Password (will prompt if omitted)')
    args = parser.parse_args()

    password = args.password
    if not password:
        password = getpass.getpass('Password: ')
        confirm = getpass.getpass('Confirm Password: ')
        if password != confirm:
            print('Error: passwords do not match')
            sys.exit(1)

    app = create_app()
    with app.app_context():
        # ensure tables exist
        db.create_all()

        user = User.query.filter_by(email=args.email).first()
        if user:
            print(f'User with email {args.email} already exists. Updating to admin...')
            user.role = 'admin'
            user.name = args.name or user.name
            if password:
                user.password = generate_password_hash(password)
            db.session.commit()
            print('User promoted to admin:', args.email)
        else:
            hashed = generate_password_hash(password)
            admin = User(email=args.email, name=args.name, password=hashed, role='admin')
            db.session.add(admin)
            db.session.commit()
            print('Admin created:', args.email)


if __name__ == '__main__':
    main()
