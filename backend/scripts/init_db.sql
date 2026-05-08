-- Bootstrap pgvector and gen_random_uuid() at container init.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
