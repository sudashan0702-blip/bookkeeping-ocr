"""
Batch Processor
Process multiple documents from a folder
"""

import os
import glob
from pathlib import Path
from datetime import datetime

from src.processors.document_processor import DocumentProcessor


class BatchProcessor:
    """Process multiple documents in batch"""
    
    def __init__(self):
        self.processor = DocumentProcessor()
        
    def process_folder(self, folder_path: str, company_names: list = None, 
                       file_extensions: list = None):
        """
        Process all documents in a folder
        
        Args:
            folder_path: Path to folder containing documents
            company_names: Your company names for AP/AR classification
            file_extensions: List of file extensions to process (default: common image/pdf types)
            
        Returns:
            dict: Batch processing results
        """
        if file_extensions is None:
            file_extensions = ['*.jpg', '*.jpeg', '*.png', '*.pdf', '*.JPG', '*.PNG']
        
        # Find all files
        files = []
        for ext in file_extensions:
            pattern = os.path.join(folder_path, ext)
            files.extend(glob.glob(pattern))
        
        if not files:
            print(f"❌ No files found in {folder_path}")
            return None
        
        print(f"\n📁 Found {len(files)} document(s) to process\n")
        
        results = {
            'folder': folder_path,
            'total_files': len(files),
            'processed': [],
            'success_count': 0,
            'failed_count': 0,
            'start_time': datetime.now().isoformat()
        }
        
        # Process each file
        for i, file_path in enumerate(files, 1):
            print(f"\n{'='*70}")
            print(f"[{i}/{len(files)}] Processing: {os.path.basename(file_path)}")
            print('='*70)
            
            result = self.processor.process_document(file_path, company_names)
            results['processed'].append(result)
            
            if result['status'] == 'success':
                results['success_count'] += 1
            else:
                results['failed_count'] += 1
        
        results['end_time'] = datetime.now().isoformat()
        results['success_rate'] = (results['success_count'] / len(files)) * 100
        
        # Print summary
        self.print_summary(results)
        
        return results
    
    def print_summary(self, results: dict):
        """Print batch processing summary"""
        print("\n" + "="*70)
        print("BATCH PROCESSING SUMMARY")
        print("="*70)
        print(f"Total Files:     {results['total_files']}")
        print(f"✅ Successful:    {results['success_count']}")
        print(f"❌ Failed:        {results['failed_count']}")
        print(f"📊 Success Rate:  {results['success_rate']:.1f}%")
        print("="*70)
        
        # Show failed files
        if results['failed_count'] > 0:
            print("\n❌ Failed Files:")
            for r in results['processed']:
                if r['status'] != 'success':
                    print(f"   • {r['filename']}: {r.get('error', 'Unknown error')}")
        
        # Show processed transactions
        if results['success_count'] > 0:
            print("\n✅ Processed Transactions:")
            for r in results['processed']:
                if r['status'] == 'success':
                    td = r['transaction_data']
                    print(f"   • {td['number']} - {td['type']} - ${td['amount']:.2f} - {td['category']}")


# CLI interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Batch process invoice/receipt documents')
    parser.add_argument('--folder', required=True, help='Path to folder with documents')
    parser.add_argument('--company', nargs='+', help='Your company names for AP/AR classification')
    
    args = parser.parse_args()
    
    print("="*70)
    print("BATCH PROCESSOR")
    print("="*70)
    
    processor = BatchProcessor()
    processor.process_folder(args.folder, args.company)