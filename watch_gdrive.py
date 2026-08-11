"""
Google Drive Watcher
Monitors Inbox folder and automatically processes new invoices
"""
import os
import time
import sys
from datetime import datetime
from src.integrations.gdrive_manager import GoogleDriveManager
from src.processors.document_processor import DocumentProcessor

# Supported file types
SUPPORTED_MIME_TYPES = [
    'image/png',
    'image/jpeg',
    'application/pdf'
]

class GoogleDriveWatcher:
    """Watch Google Drive folder and process new files"""
    
    def __init__(self):
        """Initialize watcher with folder IDs from environment"""
        self.gdrive = GoogleDriveManager()
        self.processor = DocumentProcessor()
        
        # Get folder IDs from environment
        self.inbox_folder_id = os.getenv('INBOX_FOLDER_ID', '18HZetOt9hDUejlTvDp-mq5SOkDVWVIbM')
        self.processing_folder_id = os.getenv('PROCESSING_FOLDER_ID', '1qhP3pTrYunlmdYed4tCMH-kZD2YslQhS')
        self.completed_folder_id = os.getenv('COMPLETED_FOLDER_ID', '123lGRr75M856PLebYYD_zd1f_iafRfFm')
        self.failed_folder_id = os.getenv('FAILED_FOLDER_ID', '1j65rE0OWISQxbDcCsZJwig7oeGf4vbpM')
        
        # Validate folder IDs
        if not all([self.inbox_folder_id, self.processing_folder_id, 
                   self.completed_folder_id, self.failed_folder_id]):
            raise ValueError(
                "Missing folder IDs in .env file.\n"
                "Please run: python authenticate_gdrive.py\n"
                "And add the folder IDs to .env"
            )
        
        # Track processed files
        self.processed_files = set()
        
        # Temporary download folder
        self.temp_folder = 'data/temp/'
        os.makedirs(self.temp_folder, exist_ok=True)
    
    def watch(self, interval=30, single_run=False):
        """
        Watch inbox folder for new files
        
        Args:
            interval: Check interval in seconds
            single_run: If True, process once and exit
        """
        print("=" * 80)
        print("👀 GOOGLE DRIVE WATCHER STARTED")
        print("=" * 80)
        print(f"📁 Monitoring: Invoices/Inbox")
        print(f"⏱️  Check interval: {interval} seconds")
        print(f"📂 Temp folder: {self.temp_folder}")
        print(f"📋 Folder IDs:")
        print(f"   Inbox: {self.inbox_folder_id}")
        print(f"   Processing: {self.processing_folder_id}")
        print(f"   Completed: {self.completed_folder_id}")
        print(f"   Failed: {self.failed_folder_id}")
        print("=" * 80)
        
        if single_run:
            print("🔄 Single run mode - will process once and exit")
        else:
            print("♾️  Continuous mode - press Ctrl+C to stop")
        
        print()
        
        try:
            while True:
                self._check_and_process()
                
                if single_run:
                    print("\n✅ Single run complete")
                    break
                
                # Wait for next check
                print(f"\n⏳ Waiting {interval} seconds...\n")
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\n⚠️  Watcher stopped by user")
            print("=" * 80)
    
    def _check_and_process(self):
        """Check inbox and process new files"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] 🔍 Checking inbox...")
        
        # List files in inbox
        files = self.gdrive.list_files(
            self.inbox_folder_id,
            mime_types=SUPPORTED_MIME_TYPES
        )
        
        # Filter out already processed files
        new_files = [f for f in files if f['id'] not in self.processed_files]
        
        if not new_files:
            print(f"[{timestamp}] 📭 No new files")
            return
        
        print(f"[{timestamp}] 📨 Found {len(new_files)} new file(s)")
        
        # Process each file
        for file_info in new_files:
            self._process_file(file_info)
    
    def _process_file(self, file_info):
        """Process a single file"""
        file_id = file_info['id']
        filename = file_info['name']
        
        print(f"\n{'='*80}")
        print(f"📄 Processing: {filename}")
        print(f"{'='*80}")
        
        # Mark as being processed
        self.processed_files.add(file_id)
        
        # 1. Move to Processing folder
        print("📦 [1/6] Moving to Processing folder...")
        if not self.gdrive.move_file(file_id, self.processing_folder_id):
            print("❌ Could not move file, skipping")
            return
        print("✅ Moved to Processing")
        
        # 2. Download file
        print("⬇️  [2/6] Downloading file...")
        local_path = os.path.join(self.temp_folder, filename)
        
        if not self.gdrive.download_file(file_id, local_path):
            print("❌ Download failed")
            self.gdrive.move_file(file_id, self.failed_folder_id)
            return
        print(f"✅ Downloaded to: {local_path}")
        
        # 3. Process document
        print("🔄 [3/6] Processing document...")
        result_file_id = None
        try:
            # Process document (saves to DB by default)
            result = self.processor.process_document(local_path)
            
            print(f"✅ Processing complete: {result['status']}")
            
            # 4. Upload results
            print("⬆️  [4/6] Uploading results...")
            result_filename = f"{os.path.splitext(filename)[0]}_processed.json"
            result_path = result.get('result_file')
            
            if result_path and os.path.exists(result_path):
                result_file_id = self.gdrive.upload_file(
                    result_path,
                    self.processing_folder_id,
                    result_filename
                )
                if result_file_id:
                    print(f"✅ Uploaded: {result_filename}")
                else:
                    print("⚠️  Could not upload result file")
            
            # 5. Move to appropriate folder
            if result['status'] == 'success':
                print("📁 [5/6] Moving to Completed folder...")
                self.gdrive.move_file(file_id, self.completed_folder_id)
                if result_file_id:
                    self.gdrive.move_file(result_file_id, self.completed_folder_id)
                print("✅ Moved to Completed")
            else:
                print("📁 [5/6] Moving to Failed folder...")
                self.gdrive.move_file(file_id, self.failed_folder_id)
                if result_file_id:
                    self.gdrive.move_file(result_file_id, self.failed_folder_id)
                print("⚠️  Moved to Failed")
            
        except Exception as e:
            print(f"❌ Processing error: {e}")
            self.gdrive.move_file(file_id, self.failed_folder_id)
        
        # 6. Cleanup
        print("🧹 [6/6] Cleaning up...")
        try:
            if os.path.exists(local_path):
                os.remove(local_path)
            print("✅ Temporary file deleted")
        except Exception as e:
            print(f"⚠️  Could not delete temp file: {e}")
        
        print("=" * 80)


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Watch Google Drive for new invoices')
    parser.add_argument('--interval', type=int, default=30, 
                       help='Check interval in seconds (default: 30)')
    parser.add_argument('--once', action='store_true',
                       help='Process once and exit')
    
    args = parser.parse_args()
    
    try:
        watcher = GoogleDriveWatcher()
        watcher.watch(interval=args.interval, single_run=args.once)
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()