-- Database Optimization Script for Deadlock Prevention
-- Run this on your WebSiteScrape database

USE WebSiteScrape;
GO

-- 1. Ensure proper indexes exist to reduce lock escalation
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_Pages_URL' AND object_id = OBJECT_ID('pages'))
BEGIN
    CREATE UNIQUE NONCLUSTERED INDEX IX_Pages_URL ON pages(url);
    PRINT 'Created index IX_Pages_URL';
END
GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_Links_FromPageId' AND object_id = OBJECT_ID('links'))
BEGIN
    CREATE NONCLUSTERED INDEX IX_Links_FromPageId ON links(from_page_id);
    PRINT 'Created index IX_Links_FromPageId';
END
GO

-- 2. Set READ_COMMITTED_SNAPSHOT isolation to reduce blocking
IF (SELECT is_read_committed_snapshot_on FROM sys.databases WHERE name = 'WebSiteScrape') = 0
BEGIN
    ALTER DATABASE WebSiteScrape SET READ_COMMITTED_SNAPSHOT ON;
    PRINT 'Enabled READ_COMMITTED_SNAPSHOT isolation';
END
GO

-- 3. Optional: Monitor deadlocks with extended events (for debugging)
-- Uncomment to enable deadlock monitoring
/*
IF EXISTS (SELECT * FROM sys.server_event_sessions WHERE name = 'DeadlockMonitor')
    DROP EVENT SESSION DeadlockMonitor ON SERVER;
GO

CREATE EVENT SESSION DeadlockMonitor ON SERVER
ADD EVENT sqlserver.xml_deadlock_report
ADD TARGET package0.event_file(SET filename=N'C:\Temp\DeadlockMonitor.xel')
WITH (MAX_MEMORY=4096 KB, EVENT_RETENTION_MODE=ALLOW_SINGLE_EVENT_LOSS, 
      MAX_DISPATCH_LATENCY=30 SECONDS, MAX_EVENT_SIZE=0 KB, 
      MEMORY_PARTITION_MODE=NONE, TRACK_CAUSALITY=OFF, STARTUP_STATE=ON);
GO

ALTER EVENT SESSION DeadlockMonitor ON SERVER STATE = START;
GO
*/

PRINT 'Database optimization complete!';
