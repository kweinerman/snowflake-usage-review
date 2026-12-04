-- Run as <app_role>. Replace the placeholders first.
USE ROLE <app_role>;
USE WAREHOUSE <wh>;

CREATE STAGE IF NOT EXISTS <db>.<schema>.CREDIT_USAGE_APP_STAGE
  ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE');

-- Upload the app from the repo root. Run these from SnowSQL or the Snowflake CLI (snow sql -f),
-- or use `snow streamlit deploy` instead of the manual steps below.
-- PUT file://app/streamlit_app.py       @<db>.<schema>.CREDIT_USAGE_APP_STAGE/app                AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
-- PUT file://app/environment.yml        @<db>.<schema>.CREDIT_USAGE_APP_STAGE/app                AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
-- PUT file://app/shared/sqltemplates.py @<db>.<schema>.CREDIT_USAGE_APP_STAGE/app/shared         AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
-- PUT file://app/shared/sql/*.sql       @<db>.<schema>.CREDIT_USAGE_APP_STAGE/app/shared/sql     AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

CREATE OR REPLACE STREAMLIT <db>.<schema>.CREDIT_USAGE_APP
  ROOT_LOCATION = '@<db>.<schema>.CREDIT_USAGE_APP_STAGE/app'
  MAIN_FILE = 'streamlit_app.py'
  QUERY_WAREHOUSE = <wh>
  TITLE = 'Snowflake usage review';

-- Give viewers access to the app
-- GRANT USAGE ON STREAMLIT <db>.<schema>.CREDIT_USAGE_APP TO ROLE <viewer_role>;
