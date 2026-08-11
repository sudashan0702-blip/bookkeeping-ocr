"""
Google Drive Authentication
First-time setup to authenticate with Google Drive
"""
import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# Scopes - what permissions we need
# Using full Drive access to work with all files
SCOPES = [
    'https://www.googleapis.com/auth/drive'
]

def authenticate():
    """
    Authenticate with Google Drive and save token
    Returns: Google Drive service object
    """
    creds = None
    token_file = 'token.json'
    credentials_file = 'credentials.json'
    
    # Check if credentials.json exists
    if not os.path.exists(credentials_file):
        print("❌ credentials.json not found!")
        print("\n📋 Please follow these steps:")
        print("1. Go to: https://console.cloud.google.com/")
        print("2. Enable Google Drive API")
        print("3. Create OAuth 2.0 credentials")
        print("4. Download as 'credentials.json'")
        print("5. Place it in the project root")
        return None
    
    # Check if we already have a token
    if os.path.exists(token_file):
        print("📂 Found existing token.json")
        try:
            with open(token_file, 'rb') as token:
                creds = pickle.load(token)
            print("✅ Loaded existing credentials")
        except Exception as e:
            print(f"⚠️  Could not load token: {e}")
            creds = None
    
    # If no valid credentials, authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("🔄 Refreshing expired token...")
            try:
                creds.refresh(Request())
                print("✅ Token refreshed")
            except Exception as e:
                print(f"❌ Could not refresh token: {e}")
                creds = None
        
        if not creds:
            print("\n🔐 Starting authentication flow...")
            print("📱 Your browser will open shortly...")
            print("👉 Please sign in and authorize the application")
            
            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    credentials_file, SCOPES
                )
                creds = flow.run_local_server(port=0)
                print("✅ Authentication successful!")
            except Exception as e:
                print(f"❌ Authentication failed: {e}")
                return None
        
        # Save the credentials for next time
        try:
            with open(token_file, 'wb') as token:
                pickle.dump(creds, token)
            print(f"💾 Saved credentials to {token_file}")
        except Exception as e:
            print(f"⚠️  Could not save token: {e}")
    
    # Build the service
    try:
        service = build('drive', 'v3', credentials=creds)
        print("✅ Google Drive service created")
        return service
    except Exception as e:
        print(f"❌ Could not create service: {e}")
        return None

def test_connection(service):
    """Test the connection by listing some files"""
    if not service:
        return False
    
    try:
        print("\n📂 Testing connection...")
        print("Fetching your recent files...\n")
        
        results = service.files().list(
            pageSize=5,
            fields="files(id, name, mimeType, createdTime)"
        ).execute()
        
        files = results.get('files', [])
        
        if not files:
            print("📭 No files found (this is okay for new accounts)")
        else:
            print(f"✅ Found {len(files)} recent files:")
            for file in files:
                print(f"   • {file['name']} ({file['mimeType']})")
        
        print("\n🎉 Connection successful!")
        return True
        
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False

def create_folder_structure(service):
    """Create the required folder structure in Google Drive"""
    if not service:
        return
    
    print("\n📁 Creating folder structure...")
    
    folders = {
        'Invoices': None,
        'Inbox': None,
        'Processing': None,
        'Completed': None,
        'Failed': None
    }
    
    try:
        # Create main Invoices folder
        file_metadata = {
            'name': 'Invoices',
            'mimeType': 'application/vnd.google-apps.folder'
        }
        
        # Check if Invoices folder exists
        results = service.files().list(
            q="name='Invoices' and mimeType='application/vnd.google-apps.folder' and trashed=false",
            fields="files(id, name)"
        ).execute()
        
        if results.get('files'):
            folders['Invoices'] = results['files'][0]['id']
            print(f"✅ Found existing 'Invoices' folder")
        else:
            folder = service.files().create(body=file_metadata, fields='id').execute()
            folders['Invoices'] = folder.get('id')
            print(f"✅ Created 'Invoices' folder")
        
        # Create subfolders
        subfolder_names = ['Inbox', 'Processing', 'Completed', 'Failed']
        
        for subfolder_name in subfolder_names:
            # Check if subfolder exists
            results = service.files().list(
                q=f"name='{subfolder_name}' and '{folders['Invoices']}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false",
                fields="files(id, name)"
            ).execute()
            
            if results.get('files'):
                folders[subfolder_name] = results['files'][0]['id']
                print(f"✅ Found existing '{subfolder_name}' folder")
            else:
                file_metadata = {
                    'name': subfolder_name,
                    'mimeType': 'application/vnd.google-apps.folder',
                    'parents': [folders['Invoices']]
                }
                folder = service.files().create(body=file_metadata, fields='id').execute()
                folders[subfolder_name] = folder.get('id')
                print(f"✅ Created '{subfolder_name}' folder")
        
        print("\n📋 Folder IDs (save these in .env):")
        print(f"INBOX_FOLDER_ID={folders['Inbox']}")
        print(f"PROCESSING_FOLDER_ID={folders['Processing']}")
        print(f"COMPLETED_FOLDER_ID={folders['Completed']}")
        print(f"FAILED_FOLDER_ID={folders['Failed']}")
        
        return folders
        
    except Exception as e:
        print(f"❌ Could not create folders: {e}")
        return None

if __name__ == "__main__":
    print("=" * 80)
    print("🔐 GOOGLE DRIVE AUTHENTICATION")
    print("=" * 80)
    
    # Authenticate
    service = authenticate()
    
    if service:
        # Test connection
        if test_connection(service):
            # Create folder structure
            folders = create_folder_structure(service)
            
            if folders:
                print("\n" + "=" * 80)
                print("✅ SETUP COMPLETE!")
                print("=" * 80)
                print("\n📝 Next steps:")
                print("1. Copy the folder IDs above to your .env file")
                print("2. Drop invoice files into the 'Invoices/Inbox' folder in Google Drive")
                print("3. Run: python watch_gdrive.py")
                print("\n" + "=" * 80)
    else:
        print("\n❌ Authentication failed. Please check the setup guide.")