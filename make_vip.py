#!/usr/bin/env python3
"""
Script to mark users as VIP in the FileVault application
Usage: python make_vip.py <email> [--remove]
"""

import json
import sys
import os

def load_users():
    """Load users from JSON file"""
    users_file = 'users.json'
    if not os.path.exists(users_file):
        return {}
    
    with open(users_file, 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def save_users(users):
    """Save users to JSON file"""
    with open('users.json', 'w') as f:
        json.dump(users, f, indent=4)

def find_user_by_email(users, email):
    """Find user ID by email"""
    for user_id, user_data in users.items():
        if user_data.get('email') == email:
            return user_id
    return None

def make_vip(email, remove=False):
    """Mark user as VIP or remove VIP status"""
    users = load_users()
    
    if not users:
        print("❌ No users found in the system.")
        return False
    
    user_id = find_user_by_email(users, email)
    
    if not user_id:
        print(f"❌ User with email '{email}' not found.")
        print("\n📋 Available users:")
        for uid, user_data in users.items():
            vip_status = "VIP" if user_data.get('vip', False) else "Regular"
            print(f"  • {user_data.get('email', 'Unknown')} ({vip_status})")
        return False
    
    if remove:
        users[user_id]['vip'] = False
        save_users(users)
        print(f"✅ Removed VIP status from user: {email}")
    else:
        users[user_id]['vip'] = True
        save_users(users)
        print(f"✅ Granted VIP status to user: {email}")
        print("🎉 This user now has unlimited storage!")
    
    return True

def list_users():
    """List all users and their VIP status"""
    users = load_users()
    
    if not users:
        print("❌ No users found in the system.")
        return
    
    print("📋 All Users:")
    print("-" * 50)
    
    for user_id, user_data in users.items():
        email = user_data.get('email', 'Unknown')
        vip_status = "👑 VIP" if user_data.get('vip', False) else "👤 Regular"
        join_date = user_data.get('join_date', 'Unknown')[:10] if user_data.get('join_date') else 'Unknown'
        
        print(f"{vip_status} | {email} | Joined: {join_date}")

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("🔧 FileVault VIP Management Tool")
        print("=" * 40)
        print("\nUsage:")
        print("  python make_vip.py <email>           # Grant VIP status")
        print("  python make_vip.py <email> --remove  # Remove VIP status")
        print("  python make_vip.py --list            # List all users")
        print("\nExamples:")
        print("  python make_vip.py user@example.com")
        print("  python make_vip.py user@example.com --remove")
        print("  python make_vip.py --list")
        return
    
    if sys.argv[1] == '--list':
        list_users()
        return
    
    email = sys.argv[1]
    remove = '--remove' in sys.argv
    
    print("🔧 FileVault VIP Management Tool")
    print("=" * 40)
    
    if make_vip(email, remove):
        print("\n💡 Changes will take effect when the user logs in again.")
    else:
        print("\n❌ Operation failed.")

if __name__ == "__main__":
    main()