-- What the agent's MySQL account (AGENT_DB_USER in secrets/.env.dev) may read.
-- Follows specs/agent/agent_spec.md and the tools in schemas/toolSchemas.py: read only, nothing else.
--
-- Run it once as an admin (e.g. in MySQL Workbench). Before running, replace:
--   {agentUser}  the value of AGENT_DB_USER
--   {agentHost}  the host the account was created with, see: SELECT user, host FROM mysql.user;
--   {database}   the value of DB_NAME (keep the backticks around it: a name like bank-complaint needs them)
-- Don't commit the file with the real names in it.
--
-- MySQL can only limit tables and columns, not rows. Rows are limited by the tools:
-- they only take a complaint id and find everything else through it.


-- ===== WHAT THE TOOLS READ =====

-- the complaint and its status history (getComplaint, getComplaintStatusHistory)
GRANT SELECT ON `{database}`.complaint TO '{agentUser}'@'{agentHost}';
GRANT SELECT ON `{database}`.complaint_status_history TO '{agentUser}'@'{agentHost}';

-- the customer, without email and phone_number (FR-015), so the agent can't read them even by mistake
GRANT SELECT (customer_id, first_name, last_name, segment, date_created)
    ON `{database}`.customer TO '{agentUser}'@'{agentHost}';

-- the account (getAccount). account_number is readable, the tool only returns its last 4 digits
GRANT SELECT ON `{database}`.account TO '{agentUser}'@'{agentHost}';

-- facts about the account and the customer (getServiceRequests, getTransactions, getFees)
GRANT SELECT ON `{database}`.service_request TO '{agentUser}'@'{agentHost}';
GRANT SELECT ON `{database}`.transactions TO '{agentUser}'@'{agentHost}';
GRANT SELECT ON `{database}`.fee TO '{agentUser}'@'{agentHost}';

-- the policies in the database (getPolicyDocument, getPolicySection)
GRANT SELECT ON `{database}`.policy_document TO '{agentUser}'@'{agentHost}';
GRANT SELECT ON `{database}`.policy_section TO '{agentUser}'@'{agentHost}';


-- ===== NOT GRANTED, ON PURPOSE =====
-- No INSERT, UPDATE or DELETE anywhere: the agent only returns a draft, the workflow saves it.
-- audit_log: the agent never reads or writes it, the tool layer records the agent.
-- employee: not needed, the agent only sees employee ids.
-- investigation, recommendation, review_request, review_decision, customer_response: no tool reads them yet.
--   Grant SELECT on investigation together with the tool that needs it.
-- customer.email, customer.phone_number: personal data.


-- ===== CHECK =====
-- Should list USAGE plus the grants above, and nothing else:
SHOW GRANTS FOR '{agentUser}'@'{agentHost}';
