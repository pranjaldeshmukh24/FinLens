
BEGIN;

-- TABLE 1: Original document details

CREATE TABLE public.documents (
    doc_id TEXT PRIMARY KEY,
    company TEXT NOT NULL,
    ticker TEXT NOT NULL,
    sector TEXT,
    doc_type TEXT NOT NULL,
    report_fy TEXT NOT NULL,
    report_quarter TEXT,
    published_at DATE,
    source_url TEXT NOT NULL,
    local_path TEXT,
    sha256 TEXT NOT NULL,
    version INTEGER DEFAULT 1,
    supersedes_id TEXT REFERENCES public.documents(doc_id),
    rights_status TEXT DEFAULT 'pending',
    extraction_status TEXT DEFAULT 'pending',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (source_url, sha256)
);

-- TABLE 2: Extracted text and financial tables

CREATE TABLE public.evidence_blocks (
    block_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL
        REFERENCES public.documents(doc_id),
    page_from INTEGER,
    page_to INTEGER,
    sheet_name TEXT,
    cell_range TEXT,
    section TEXT,
    kind TEXT NOT NULL
        CHECK (kind IN ('text', 'table')),
    full_text TEXT,
    table_json JSONB,
    headings JSONB,
    footnotes TEXT,
    source_locator TEXT,
    quality_status TEXT DEFAULT 'pending',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- TABLE 3: Chunks

CREATE TABLE public.chunks (
    chunk_id TEXT PRIMARY KEY,
    block_id TEXT NOT NULL
        REFERENCES public.evidence_blocks(block_id),
    config_id TEXT NOT NULL,
    text TEXT NOT NULL,
    token_count INTEGER,
    start_offset INTEGER,
    end_offset INTEGER,
    ticker TEXT NOT NULL,
    evidence_periods TEXT[],
    reporting_basis TEXT,
    currency TEXT,
    unit TEXT,
    approved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- TABLE 4: Vector embeddings

CREATE TABLE public.embeddings (
    chunk_id TEXT NOT NULL
        REFERENCES public.chunks(chunk_id),
    model_id TEXT NOT NULL,
    model_revision TEXT NOT NULL,
    dimension INTEGER DEFAULT 384
        CHECK (dimension = 384),
    embedding extensions.vector(384) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (chunk_id, model_id, model_revision)
);

-- Indexes for faster filtering

CREATE INDEX documents_ticker_idx
ON public.documents(ticker);

CREATE INDEX evidence_doc_idx
ON public.evidence_blocks(doc_id);

CREATE INDEX chunks_block_idx
ON public.chunks(block_id);

CREATE INDEX chunks_ticker_idx
ON public.chunks(ticker);

CREATE INDEX chunks_config_idx
ON public.chunks(config_id);

CREATE INDEX chunks_period_idx
ON public.chunks USING GIN(evidence_periods);

-- Enable database security

ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.evidence_blocks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.embeddings ENABLE ROW LEVEL SECURITY;

-- Block direct access by public users

REVOKE ALL ON
    public.documents,
    public.evidence_blocks,
    public.chunks,
    public.embeddings
FROM PUBLIC, anon, authenticated;

-- Allow our private Python backend to access the tables

GRANT SELECT, INSERT, UPDATE, DELETE ON
    public.documents,
    public.evidence_blocks,
    public.chunks,
    public.embeddings
TO service_role;

COMMIT;
