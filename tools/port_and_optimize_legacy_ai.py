# -*- coding: utf-8 -*-
"""
Compatibility shim: legacy stateful `kr_blackice` AI porting has been replaced by
`tools/build_stateless_ai.py` (100% stateless native HOI4 triggers, modern KR 1.5+ tags,
cross-platform macOS/Windows/Linux compatible).
"""

from build_stateless_ai import main

if __name__ == "__main__":
    print("[INFO] Redirecting to stateless native-trigger AI builder (`tools/build_stateless_ai.py`)...")
    main()
