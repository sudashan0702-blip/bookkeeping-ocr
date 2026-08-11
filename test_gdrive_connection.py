"""
Quick test of Google Drive connection and folder access
"""
from src.integrations.gdrive_manager import GoogleDriveManager

# Your folder IDs
INBOX_FOLDER_ID = "18HZetOt9hDUejlTvDp-mq5SOkDVWVIbM"
PROCESSING_FOLDER_ID = "1qhP3pTrYunlmdYed4tCMH-kZD2YslQhS"
COMPLETED_FOLDER_ID = "123lGRr75M856PLebYYD_zd1f_iafRfFm"
FAILED_FOLDER_ID = "1j65rE0OWISQxbDcCsZJwig7oeGf4vbpM"

def test_connection():
    """Test Google Drive connection and folder access"""
    print("=" * 80)
    print("🔍 TESTING GOOGLE DRIVE CONNECTION")
    print("=" * 80)
    
    try:
        # Initialize manager
        print("\n1️⃣ Authenticating...")
        manager = GoogleDriveManager()
        print("✅ Authentication successful!")
        
        # Test each folder
        folders = {
            "Inbox": INBOX_FOLDER_ID,
            "Processing": PROCESSING_FOLDER_ID,
            "Completed": COMPLETED_FOLDER_ID,
            "Failed": FAILED_FOLDER_ID
        }
        
        print("\n2️⃣ Testing folder access...\n")
        
        for folder_name, folder_id in folders.items():
            try:
                files = manager.list_files(folder_id)
                print(f"✅ {folder_name:12} - {len(files)} file(s)")
                
                # Show files if any
                if files:
                    for file in files[:3]:  # Show first 3
                        print(f"   • {file['name']}")
                    if len(files) > 3:
                        print(f"   ... and {len(files) - 3} more")
                        
            except Exception as e:
                print(f"❌ {folder_name:12} - Error: {e}")
        
        print("\n" + "=" * 80)
        print("✅ CONNECTION TEST COMPLETE!")
        print("=" * 80)
        print("\n📝 Next steps:")
        print("1. Upload a test invoice to Invoices/Inbox/ in Google Drive")
        print("2. Run: python watch_gdrive.py --once")
        print("3. Check the results!")
        
        return True
        
    except FileNotFoundError:
        print("❌ token.json not found!")
        print("\n📋 Please run: python authenticate_gdrive.py")
        return False
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_connection()