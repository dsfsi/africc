"""africc — rebuild the AfriCC African Common Crawl corpus from released indices.

The corpus is released as per-document WARC pointers (indices) plus this code,
not as redistributed text. ``africc populate`` fetches the records, ``africc
extract`` turns them into clean African-language text, and ``africc tokenise``
produces Gemma-4 token shards.
"""
__version__ = "0.1.0"

from .wura import load_wura, WURA_LANGUAGES  # noqa: E402,F401
