"""
Google Drive Manager
Handle all Google Drive operations: list, download, upload, move files
"""
import os
import io
import pickle
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
from google.auth.transport.requests import Request

class GoogleDriveManager:
    """Manage Google Drive operations"""
    
    def __init__(self, token_file='token.json'):
        """Initialize with saved credentials"""
        self.service = None
        self.token_file = token_file
        self._authenticate()
    
    def _authenticate(self):
        """Load credentials from token file"""
        if not os.path.exists(self.token_file):
            raise FileNotFoundError(
                f"Token file not found: {self.token_file}\n"
                "Please run: python authenticate_gdrive.py"
            )
        
        with open(self.token_file, 'rb') as token:
            creds = pickle.load(token)
        
        # Refresh if expired
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        
        self.service = build('drive', 'v3', credentials=creds)
    
    def list_files(self, folder_id, mime_types=None):
        """
        List files in a folder
        
        Args:
            folder_id: Google Drive folder ID
            mime_types: List of MIME types to filter (e.g., ['image/png', 'application/pdf'])
        
        Returns:
            List of file dictionaries
        """
        query = f"'{folder_id}' in parents and trashed=false"
        
        if mime_types:
            mime_query = " or ".join([f"mimeType='{mt}'" for mt in mime_types])
            query += f" and ({mime_query})"
        
        try:
            results = self.service.files().list(
                q=query,
                fields="files(id, name, mimeType, createdTime, modifiedTime, size)",
                orderBy="createdTime desc"
            ).execute()
            
            return results.get('files', [])
        except Exception as e:
            print(f"❌ Error listing files: {e}")
            return []
    
    def download_file(self, file_id, destination_path):
        """
        Download a file from Google Drive
        
        Args:
            file_id: Google Drive file ID
            destination_path: Local path to save the file
        
        Returns:
            True if successful, False otherwise
        """
        try:
            request = self.service.files().get_media(fileId=file_id)
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(destination_path), exist_ok=True)
            
            # Download file
            fh = io.FileIO(destination_path, 'wb')
            downloader = MediaIoBaseDownload(fh, request)
            
            done = False
            while not done:
                status, done = downloader.next_chunk()
            
            fh.close()
            return True
            
        except Exception as e:
            print(f"❌ Error downloading file: {e}")
            return False
    
    def upload_file(self, local_path, folder_id, filename=None):
        """
        Upload a file to Google Drive
        
        Args:
            local_path: Path to local file
            folder_id: Google Drive folder ID to upload to
            filename: Name for the file in Drive (defaults to local filename)
        
        Returns:
            File ID if successful, None otherwise
        """
        try:
            if not filename:
                filename = os.path.basename(local_path)
            
            # Determine MIME type
            mime_type = self._get_mime_type(local_path)
            
            file_metadata = {
                'name': filename,
                'parents': [folder_id]
            }
            
            media = MediaFileUpload(local_path, mimetype=mime_type, resumable=True)
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            return file.get('id')
            
        except Exception as e:
            print(f"❌ Error uploading file: {e}")
            return None
    
    def move_file(self, file_id, new_folder_id):
        """
        Move a file to a different folder
        
        Args:
            file_id: Google Drive file ID
            new_folder_id: Destination folder ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get current parents
            file = self.service.files().get(
                fileId=file_id,
                fields='parents'
            ).execute()
            
            previous_parents = ",".join(file.get('parents', []))
            
            # Move file
            self.service.files().update(
                fileId=file_id,
                addParents=new_folder_id,
                removeParents=previous_parents,
                fields='id, parents'
            ).execute()
            
            return True
            
        except Exception as e:
            print(f"❌ Error moving file: {e}")
            return False
    
    def delete_file(self, file_id):
        """
        Delete a file (move to trash)
        
        Args:
            file_id: Google Drive file ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self.service.files().delete(fileId=file_id).execute()
            return True
        except Exception as e:
            print(f"❌ Error deleting file: {e}")
            return False
    
    def get_file_info(self, file_id):
        """
        Get file metadata
        
        Args:
            file_id: Google Drive file ID
        
        Returns:
            File metadata dict
        """
        try:
            return self.service.files().get(
                fileId=file_id,
                fields='id, name, mimeType, size, createdTime, modifiedTime'
            ).execute()
        except Exception as e:
            print(f"❌ Error getting file info: {e}")
            return None
    
    def _get_mime_type(self, filepath):
        """Determine MIME type from file extension"""
        ext = os.path.splitext(filepath)[1].lower()
        
        mime_types = {
            '.pdf': 'application/pdf',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.json': 'application/json',
            '.txt': 'text/plain',
        }
        
        return mime_types.get(ext, 'application/octet-stream')


# Test
if __name__ == "__main__":
    print("Testing Google Drive Manager...")
    
    try:
        manager = GoogleDriveManager()
        print("✅ Authentication successful")
        
        # Test with your actual folder IDs
        inbox_folder_id = "18HZetOt9hDUejlTvDp-mq5SOkDVWVIbM"
        
        print(f"\n📂 Listing files in Inbox folder...")
        files = manager.list_files(inbox_folder_id)
        print(f"✅ Found {len(files)} files")
        
        for file in files:
            print(f"   • {file['name']} ({file['mimeType']})")
        
    except Exception as e:
        print(f"❌ Error: {e}")