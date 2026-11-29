INSERT INTO users (email) VALUES ('alice@example.com');
INSERT INTO workflows (name, owner_id)
    SELECT 'my first workflow', id FROM users WHERE email = 'alice@example.com';

SELECT u.id, u.email, u.created_at, w.id AS workflow_id, w.name
FROM users u LEFT JOIN workflows w ON w.owner_id = u.id;

DELETE FROM users WHERE email = 'alice@example.com';
SELECT count(*) AS remaining_workflows FROM workflows;

ALTER TABLE users ADD COLUMN IF NOT EXISTS email_confirmed BOOLEAN NOT NULL DEFAULT false;
\d users
