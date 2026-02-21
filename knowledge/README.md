# Knowledge Base

Drop `.md` and `.txt` files in this folder with construction estimating references, standards, and checklists.

Then run:

```bash
python vector_store/ingest.py
```

This builds `vector_store/index.npz` and `vector_store/index_meta.json` used by the hybrid retrieval tool.
