"""agent-browser: lightweight, low-disk browser for Agent automation.

Package layout:
    core.config      - configuration loading and defaults
    storage.cache    - size-capped LRU cache bookkeeping
    storage.session  - temporary browser Profile lifecycle management
    api.server       - local HTTP automation API skeleton (placeholder handlers)

The Chromium/Blink kernel integration is handled separately; this package
implements the product-layer storage governance and API scaffolding that can
be tested without a browser binary.
"""

__version__ = "0.1.0"
