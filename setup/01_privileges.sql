-- Run as ACCOUNTADMIN (or a role that can grant these). Replace the placeholders first.
-- <app_role>: role that owns and runs the app. <wh>: warehouse for app queries.

-- Read usage history (SNOWFLAKE.ACCOUNT_USAGE views)
GRANT IMPORTED PRIVILEGES ON DATABASE SNOWFLAKE TO ROLE <app_role>;

-- Run the app's queries
GRANT USAGE ON WAREHOUSE <wh> TO ROLE <app_role>;

-- Host the Streamlit app
GRANT USAGE ON SCHEMA <db>.<schema> TO ROLE <app_role>;
GRANT CREATE STREAMLIT ON SCHEMA <db>.<schema> TO ROLE <app_role>;
GRANT CREATE STAGE ON SCHEMA <db>.<schema> TO ROLE <app_role>;
