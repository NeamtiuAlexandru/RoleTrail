CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS jobs (
    id SERIAL PRIMARY KEY,
    external_hash VARCHAR(64) UNIQUE NOT NULL,
    title VARCHAR(255) NOT NULL,
    company VARCHAR(255) NOT NULL,
    location TEXT,
    url TEXT UNIQUE NOT NULL,
    source VARCHAR(100) NOT NULL,
    raw_description TEXT NOT NULL,

    similarity_score FLOAT DEFAULT NULL,
    is_relevant BOOLEAN DEFAULT TRUE,
    reported BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE jobs
ADD COLUMN IF NOT EXISTS embedding vector(384);

CREATE INDEX IF NOT EXISTS idx_jobs_reported
ON jobs (reported)
WHERE reported = FALSE;
CREATE TABLE IF NOT EXISTS applications (
    id bigserial PRIMARY KEY,
    job_id integer NOT NULL REFERENCES jobs(id) ON DELETE RESTRICT,
    application_key text NOT NULL,
    status text NOT NULL DEFAULT 'DISCOVERED' CHECK (status IN
        ('DISCOVERED','SHORTLISTED','CV_GENERATED','READY_TO_APPLY','APPLIED','INTERVIEW','REJECTED')),
    cv_snapshot jsonb,
    cv_pdf_path text,
    cv_sha256 text,
    form_answers jsonb NOT NULL DEFAULT '{}',
    status_history jsonb NOT NULL DEFAULT '[]',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    applied_at timestamptz,
    CHECK (status IN ('DISCOVERED','SHORTLISTED') OR
        (cv_snapshot IS NOT NULL AND jsonb_typeof(cv_snapshot)='object'
         AND cv_pdf_path IS NOT NULL AND cv_pdf_path <> ''
         AND cv_sha256 IS NOT NULL AND cv_sha256 ~ '^[0-9a-f]{64}$'))
);
CREATE UNIQUE INDEX IF NOT EXISTS active_job ON applications(job_id) WHERE status <> 'REJECTED';
CREATE UNIQUE INDEX IF NOT EXISTS active_identity ON applications(application_key) WHERE status <> 'REJECTED';

CREATE OR REPLACE FUNCTION guard_application() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='INSERT' THEN
        IF NEW.status <> 'DISCOVERED' THEN RAISE EXCEPTION 'Invalid initial status'; END IF;
        NEW.applied_at := NULL;
        NEW.status_history := '[]';
    ELSE
        IF (NEW.job_id, NEW.application_key) IS DISTINCT FROM (OLD.job_id, OLD.application_key)
            THEN RAISE EXCEPTION 'Immutable application identity'; END IF;
        NEW.status_history := OLD.status_history;
        NEW.applied_at := OLD.applied_at;
        IF OLD.status = NEW.status THEN
            NEW.updated_at := clock_timestamp();
            RETURN NEW;
        END IF;
        IF (OLD.status,NEW.status) NOT IN (
            ('DISCOVERED','SHORTLISTED'),('SHORTLISTED','CV_GENERATED'),
            ('CV_GENERATED','READY_TO_APPLY'),('READY_TO_APPLY','APPLIED'),
            ('APPLIED','INTERVIEW'),('APPLIED','REJECTED'))
            THEN RAISE EXCEPTION 'Invalid application transition'; END IF;
    END IF;
    NEW.updated_at := clock_timestamp();
    IF NEW.status='APPLIED' THEN NEW.applied_at := NEW.updated_at; END IF;
    NEW.status_history := NEW.status_history || jsonb_build_array(jsonb_build_object(
        'status',NEW.status,'at',NEW.updated_at,'note',current_setting('jobsearch.note',true)));
    RETURN NEW;
END $$;
CREATE OR REPLACE TRIGGER application_transition BEFORE INSERT OR UPDATE ON applications
FOR EACH ROW EXECUTE FUNCTION guard_application();

CREATE TABLE IF NOT EXISTS qa_bank (
    id bigserial PRIMARY KEY,
    question_text text NOT NULL CHECK (btrim(question_text) <> ''),
    answer_text text NOT NULL CHECK (btrim(answer_text) <> ''),
    category text NOT NULL CHECK (btrim(category) <> ''),
    embedding vector(384) NOT NULL,
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(category,question_text)
);
