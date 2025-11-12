#!/usr/bin/env python3
"""
Test script to verify that the sandbox UI is working correctly.
"""

import sys
import os

# Add the current directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_sandbox_ui():
    """Test the sandbox UI functionality."""
    try:
        # Import required modules
        from storage import Database
        from ui.sandbox_tab import SandboxTab
        import tkinter as tk
        from tkinter import ttk
        
        print("✓ Imported required modules")
        
        # Connect to the main database
        db = Database("keystroke_data.db")
        print("✓ Connected to main database")
        
        # Get scan results
        results = db.get_scan_results()
        print(f"✓ Retrieved {len(results)} scan results from database")
        
        # Create a simple UI to test the sandbox tab
        root = tk.Tk()
        root.title("Sandbox UI Test")
        root.geometry("1000x700")
        
        # Create notebook
        notebook = ttk.Notebook(root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create a mock main window
        class MockMainWindow:
            class MockApp:
                def __init__(self, database):
                    self.database = database
            
            def __init__(self, database):
                self.app = self.MockApp(database)
        
        mock_main_window = MockMainWindow(db)
        
        # Create sandbox tab
        sandbox_tab = SandboxTab(notebook, mock_main_window)
        notebook.add(sandbox_tab.frame, text="  Sandbox  ")
        
        # Load results
        sandbox_tab.load_results(results)
        print("✓ Loaded scan results into sandbox tab")
        
        # Update summary cards
        sandbox_tab._update_summary_cards()
        print("✓ Updated summary cards")
        
        print("\n✅ Sandbox UI test completed successfully!")
        print("The UI should now be visible. Close the window to exit.")
        
        # Run the UI
        root.mainloop()
        
        return True
        
    except Exception as e:
        print(f"❌ Sandbox UI test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function."""
    print("Sandbox UI Test")
    print("=" * 20)
    print("This script will:")
    print("1. Connect to the main database")
    print("2. Load scan results")
    print("3. Display them in the sandbox UI")
    print("4. Allow you to test the category buttons")
    
    print("\n" + "=" * 20)
    print("Running test...")
    
    if test_sandbox_ui():
        print("\n🎉 Success! The sandbox UI is working correctly.")
    else:
        print("\n❌ Failed to test sandbox UI.")

if __name__ == "__main__":
    main()