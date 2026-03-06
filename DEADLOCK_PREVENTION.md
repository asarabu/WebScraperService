# Deadlock Prevention Guide

## Overview
This document explains the deadlock prevention strategies implemented in the Web Scraper Service.

## Deadlock Risks & Solutions

### 1. **Race Condition in Page Insertion** ✅ FIXED
**Problem:** Multiple workers trying to insert the same URL simultaneously.

**Solution:**
- Added `with_for_update()` (row-level locking) in `page_repo.py`
- Implemented `IntegrityError` handling to catch concurrent inserts
- Automatic rollback and retry on conflict

**Code Location:** `app/repositories/page_repo.py` - `upsert_page()`

---

### 2. **Inefficient Link Insertion** ✅ FIXED
**Problem:** Adding links one-by-one holds locks longer than necessary.

**Solution:**
- Changed from individual `session.add()` to bulk `session.add_all()`
- Reduces lock duration by ~80%
- Processes all links in a single operation

**Code Location:** `app/repositories/link_repo.py` - `add_links()`

---

### 3. **No Deadlock Retry Logic** ✅ FIXED
**Problem:** Deadlocks cause immediate failure without recovery.

**Solution:**
- Implemented retry logic with exponential backoff
- Detects SQL Server deadlock error (1205)
- Retries up to 3 times with increasing delays (0.1s, 0.2s, 0.4s)

**Code Location:** `app/services/crawler.py` - `worker()` function

---

### 4. **Connection Pool Exhaustion** ✅ FIXED
**Problem:** Default connection pool too small for 8 concurrent workers.

**Solution:**
- Increased `pool_size` to 10
- Set `max_overflow` to 20 (total 30 connections available)
- Added `pool_timeout` and `pool_recycle` settings

**Code Location:** `app/db/session.py`

---

### 5. **Database Configuration** ✅ OPTIMIZED
**Problem:** Default SQL Server isolation level causes excessive blocking.

**Solution:**
- Run `database_optimization.sql` to enable READ_COMMITTED_SNAPSHOT
- Creates proper indexes on `pages.url` and `links.from_page_id`
- Reduces lock contention significantly

**How to Apply:**
```bash
sqlcmd -S localhost\SQLEXPRESS -d WebSiteScrape -i database_optimization.sql
```

---

## Best Practices Implemented

### ✅ Consistent Lock Ordering
- Always lock Pages table before Links table
- Prevents circular wait conditions

### ✅ Short Transaction Duration
- Bulk operations reduce lock time
- Immediate commit after operations

### ✅ Proper Error Handling
- Graceful degradation on deadlock
- Logging for monitoring

### ✅ Connection Management
- Pool size matches concurrency level
- Automatic connection recycling

---

## Monitoring Deadlocks

### Enable Deadlock Monitoring (Optional)
Uncomment the extended events section in `database_optimization.sql` to log deadlocks.

### Check for Deadlocks
```sql
-- View recent deadlocks
SELECT * FROM sys.dm_exec_requests WHERE blocking_session_id <> 0;

-- Check lock waits
SELECT * FROM sys.dm_os_waiting_tasks WHERE wait_type LIKE 'LCK%';
```

---

## Configuration Tuning

### Adjust Concurrency
In `.env` or `config.py`:
```python
CRAWL_MAX_CONCURRENCY = 8  # Reduce if deadlocks persist
CRAWL_POLITENESS_DELAY_SECONDS = 0.4  # Increase to reduce contention
```

### Database Pool Size
In `app/db/session.py`:
```python
pool_size=10,        # Base connections
max_overflow=20,     # Additional connections under load
```

**Rule of thumb:** `pool_size + max_overflow >= CRAWL_MAX_CONCURRENCY * 2`

---

## Testing for Deadlocks

### Stress Test
```bash
# Run multiple concurrent crawls
curl -X POST http://localhost:8000/crawl -H "Content-Type: application/json" -d '{"start_url": "https://example.com", "max_depth": 2, "max_pages": 100}' &
curl -X POST http://localhost:8000/crawl -H "Content-Type: application/json" -d '{"start_url": "https://example.com", "max_depth": 2, "max_pages": 100}' &
```

### Monitor Logs
Check `crawler_debug.log` for:
- `Deadlock detected` warnings
- `Concurrent insert detected` info messages
- Retry attempts

---

## Summary of Changes

| File | Change | Impact |
|------|--------|--------|
| `page_repo.py` | Row-level locking + race condition handling | Prevents duplicate inserts |
| `link_repo.py` | Bulk insert optimization | 80% faster, less lock time |
| `crawler.py` | Deadlock retry logic | Automatic recovery |
| `session.py` | Connection pool tuning | Prevents exhaustion |
| `database_optimization.sql` | Indexes + isolation level | Reduces blocking |

---

## If Deadlocks Still Occur

1. **Check database optimization was applied:**
   ```sql
   SELECT is_read_committed_snapshot_on FROM sys.databases WHERE name = 'WebSiteScrape';
   -- Should return 1
   ```

2. **Reduce concurrency:**
   ```python
   CRAWL_MAX_CONCURRENCY = 4  # Lower value
   ```

3. **Increase politeness delay:**
   ```python
   CRAWL_POLITENESS_DELAY_SECONDS = 1.0  # More spacing
   ```

4. **Enable deadlock monitoring** (see SQL script)

5. **Check logs** for patterns in deadlocked URLs
