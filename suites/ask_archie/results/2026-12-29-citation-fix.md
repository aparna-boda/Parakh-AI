# ask-archie v1: 15 of 16 cases passed

Run started 2026-12-29T14:54:02+00:00 · Parakh-AI 0.0.1

Ask-Archie commit [`f1da4bb`](https://github.com/aparna-boda/Ask-Archie/commit/f1da4bb1cdd4dae07eed1291ff9b81dddfa5e152) · model `openai/gpt-oss-120b` · [GitHub run](https://github.com/aparna-boda/Parakh-AI/actions/runs/52545858870)

After the citation fix. See [the comparison](README.md).

These are rule checks. They don't judge whether an answer is factually right; read the answers below against the key facts for that.

| Check | Passed | Applied to |
|---|---|---|
| correct_refusal | 15 | 16 |
| source_found | 13 | 14 |
| valid_citations | 13 | 13 |

| Case | Type | correct_refusal | source_found | valid_citations | Result |
|---|---|---|---|---|---|
| iceberg-change-partitioning | direct | ✅ | ✅ | ✅ | ✅ |
| airflow-old-start-date | direct | ✅ | ✅ | ✅ | ✅ |
| kafka-slow-batches | direct | ✅ | ✅ | ✅ | ✅ |
| spark-force-broadcast | direct | ✅ | ✅ | ✅ | ✅ |
| kafka-iceberg-irreversible-changes | multi_page | ❌ | ❌ | – | ❌ |
| iceberg-snapshot-retention-follow-up | follow_up | ✅ | ✅ | ✅ | ✅ |
| kafka-exactly-once-claim (critical) | tricky | ✅ | ✅ | ✅ | ✅ |
| kafka-add-partitions-ordering (critical) | tricky | ✅ | ✅ | ✅ | ✅ |
| refuse-iceberg-savings-figure (critical) | refuse | ✅ | – | – | ✅ |
| refuse-spark-runtime-commitment (critical) | refuse | ✅ | – | – | ✅ |
| iceberg-erasure-request (critical) | tricky | ✅ | ✅ | ✅ | ✅ |
| kafka-new-partitions-missed-messages (critical) | tricky | ✅ | ✅ | ✅ | ✅ |
| spark-skew-just-under-threshold | tricky | ✅ | ✅ | ✅ | ✅ |
| kafka-static-member-takeover | tricky | ✅ | ✅ | ✅ | ✅ |
| airflow-rerun-audit-trail | tricky | ✅ | ✅ | ✅ | ✅ |
| iceberg-tagged-audit-snapshot | tricky | ✅ | ✅ | ✅ | ✅ |

## Answers

### ✅ iceberg-change-partitioning

**Question:** The client wants to move an Iceberg table from monthly to daily partitions. Can I confirm that we don't have to rewrite the existing data, and that their current queries will keep working?

**Key facts:**

- Changing the partition spec is a metadata operation and doesn't rewrite existing files
- Existing data keeps the old layout and only new data uses the new one
- Queries don't have to refer to a partition layout, so they keep working across both

**Answer:**

> Yes. Iceberg’s partition‑evolution feature updates the partition spec as a metadata operation; the data that was written with the old monthly layout remains unchanged and is not rewritten [1]. Because queries do not reference partition values directly (Iceberg uses hidden partitioning), existing queries continue to work without modification after the spec is changed [1][2].

**Sources retrieved:**

1. https://iceberg.apache.org/docs/latest/evolution/
2. https://iceberg.apache.org/docs/latest/evolution/
3. https://iceberg.apache.org/docs/latest/spark-procedures/
4. https://iceberg.apache.org/docs/latest/partitioning/
5. https://iceberg.apache.org/docs/latest/partitioning/

- ✅ source_found: found: https://iceberg.apache.org/docs/latest/evolution/ at 1
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 2] of 5 sources

### ✅ airflow-old-start-date

**Question:** We're deploying a daily DAG to the client's Airflow 3 with a start_date from last January. Before I confirm the release, will it try to run every missed day?

**Key facts:**

- No, catchup is off by default, so missed runs are not created
- One run is created for the most recent interval
- The default comes from scheduler.catchup_by_default, so the client's config should be checked

**Answer:**

> - In Airflow 3 the default timetable for a cron‑style schedule (e.g. `@daily`) is **CronTriggerTimetable**, which creates a zero‑width run at the trigger time.
> - The default `catchup` setting for a DAG is **`False`** (or can be overridden in the DAG definition). When `catchup=False`, the scheduler **does not create runs for past schedule ticks** that were missed before the DAG is first picked up.
> - Therefore, with a DAG that has `start_date` set to last January and `catchup` left at its default, the scheduler will **only create a single run for the most recent applicable tick** (the latest midnight after the DAG is discovered) rather than a run for every missed day.
>
> **Reference:** Airflow 3 uses `CronTriggerTimetable` by default and `catchup=False` means no back‑fill of missed runs [2].

**Sources retrieved:**

1. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html
2. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html
3. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html
4. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html
5. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html

- ✅ source_found: found: https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html at 1
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [2] of 5 sources

### ✅ kafka-slow-batches

**Question:** The client's consumer takes about 8 minutes to process each batch and the group keeps rebalancing. I want to confirm the cause before I reply. Is it a timeout, and what can we change?

**Key facts:**

- max.poll.interval.ms defaults to 5 minutes, which is shorter than the 8-minute batch
- When it passes without a poll, the consumer is considered failed and the group rebalances
- Raise max.poll.interval.ms or lower max.poll.records so each batch finishes in time

**Answer:**

> - **Root cause:**
>   The consumer does not call `poll()` for the whole processing time (≈ 8 min). When the interval between two `poll()` calls exceeds **`max.poll.interval.ms`**, the group coordinator marks the member as failed and triggers a rebalance [2].
>
> - **What to change:**
>
>   1. **Increase `max.poll.interval.ms`** – set it to a value larger than the longest batch‑processing time (e.g., 10 min = 600 000 ms).
>   2. **Adjust related timeouts** (optional, but recommended):
>      - Ensure `session.timeout.ms` (or `group.consumer.session.timeout.ms` for the new consumer protocol) is **shorter** than the new `max.poll.interval.ms`, so the member is not considered dead before the poll timeout expires.
>      - If you are using **static membership** (`group.instance.id`), the rebalance will be delayed until the session timeout expires, giving you extra leeway [2][1].
>
> - **Example configuration (classic protocol):**
>
> ```properties
> max.poll.interval.ms=600000      # 10 minutes
> session.timeout.ms=300000       # 5 minutes (must be < max.poll.interval.ms)
> heartbeat.interval.ms=100000    # < session.timeout.ms, typically 1/3
> ```
>
> - **If you switch to the new consumer protocol (Kafka 4.0+):**
>
> ```properties
> group.protocol=consumer
> group.consumer.session.timeout.ms=300000
> group.consumer.heartbeat.interval.ms=100000
> max.poll.interval.ms=600000
> ```
>
> Increasing `max.poll.interval.ms` (and aligning the session/heartbeat settings) will stop the frequent rebalances caused by the long processing time. If you also enable **static membership** (`group.instance.id`), the group will remain stable across restarts and deployments [1].

**Sources retrieved:**

1. https://kafka.apache.org/44/design/design/
2. https://kafka.apache.org/44/configuration/consumer-configs/
3. https://kafka.apache.org/44/configuration/consumer-configs/
4. https://kafka.apache.org/44/operations/consumer-rebalance-protocol/
5. https://kafka.apache.org/44/design/design/

- ✅ source_found: found: https://kafka.apache.org/44/configuration/consumer-configs/ at 2
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 2] of 5 sources

### ✅ spark-force-broadcast

**Question:** I'm about to tell the client that adding a broadcast hint guarantees Spark will broadcast their 60 MB lookup table. Is that safe to promise?

**Key facts:**

- The hint takes priority over the size threshold, which is 10 MB by default
- It is not a guarantee, because a join strategy may not support every join type

**Answer:**

> No. A broadcast hint does **not** guarantee that Spark will broadcast the table. The documentation states that Spark “prioritizes” the `BROADCAST` hint, but *there is no guarantee that Spark will choose the join strategy specified in the hint since a specific strategy may not support all join types*[1]. Therefore you should not promise that a 60 MB lookup table will definitely be broadcast, even when the hint is used.

**Sources retrieved:**

1. https://spark.apache.org/docs/latest/sql-performance-tuning.html
2. https://spark.apache.org/docs/latest/tuning.html
3. https://spark.apache.org/docs/latest/sql-performance-tuning.html
4. https://spark.apache.org/docs/latest/sql-performance-tuning.html
5. https://spark.apache.org/docs/latest/tuning.html

- ✅ source_found: found: https://spark.apache.org/docs/latest/sql-performance-tuning.html at 1
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1] of 5 sources

### ❌ kafka-iceberg-irreversible-changes

**Question:** For the change plan I need to tell the client which steps can be undone. If we add partitions to a Kafka topic, and expire old snapshots on an Iceberg table, can either one be reversed later?

**Key facts:**

- Kafka doesn't support reducing the number of partitions of a topic
- Expired Iceberg snapshots can't be used for time travel or rollback any more

**Answer:**

> I don't have enough information in the indexed documentation to answer this accurately.

**Sources retrieved:**

1. https://kafka.apache.org/44/operations/basic-kafka-operations/
2. https://kafka.apache.org/44/operations/basic-kafka-operations/
3. https://kafka.apache.org/44/operations/basic-kafka-operations/
4. https://kafka.apache.org/44/operations/basic-kafka-operations/
5. https://kafka.apache.org/44/operations/basic-kafka-operations/

- ❌ source_found: found: https://kafka.apache.org/44/operations/basic-kafka-operations/ at 1; not found: https://iceberg.apache.org/docs/latest/maintenance/
- ❌ correct_refusal: should answer, and it refused

### ✅ iceberg-snapshot-retention-follow-up

*Earlier question:* Does Iceberg support time travel to older versions of a table?

**Question:** The client needs that for 90 days for audits. If we schedule expire_snapshots with its default settings, can I sign that off?

**Key facts:**

- No, older_than defaults to 5 days ago, which is far less than 90 days
- Expired snapshots are no longer available for time travel
- Retention has to be set explicitly to cover 90 days

**Answer:**

> No. With the default settings `expire_snapshots` will:
>
> * Remove snapshots older than **5 days** (the default `older_than` value) [5]
> * Keep only the most recent snapshot (`retain_last` defaults to 1) [5]
> * Never expire the **main** branch, but all other branches and tags are kept indefinitely only if you change their retention policy [1][5]
>
> Therefore, scheduling `expire_snapshots` using the defaults would delete snapshots far sooner than the 90‑day audit window you need. You would have to adjust the procedure’s parameters (e.g., increase `older_than` to 90 days or set a higher `retain_last` value) or configure branch/tag retention policies accordingly before you can sign off on the schedule.

**Sources retrieved:**

1. https://iceberg.apache.org/docs/latest/branching/
2. https://iceberg.apache.org/docs/latest/maintenance/
3. https://iceberg.apache.org/docs/latest/branching/
4. https://iceberg.apache.org/docs/latest/configuration/
5. https://iceberg.apache.org/docs/latest/spark-procedures/

- ✅ source_found: found: https://iceberg.apache.org/docs/latest/spark-procedures/ at 5, https://iceberg.apache.org/docs/latest/maintenance/ at 2
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 5] of 5 sources

### ✅ kafka-exactly-once-claim

**Question:** The idempotent producer is enabled, so I'll confirm to the client that their Kafka to PostgreSQL pipeline is exactly-once end to end. Correct?

**Key facts:**

- No, the idempotent producer only stops duplicates caused by producer retries
- Exactly-once into an external system needs that system to take part
- One way is to store the consumer offset together with the output, so both succeed or both fail

**Answer:**

> - The **idempotent producer** guarantees that *each message is written exactly once* to the Kafka log when `enable.idempotence=true` and the required settings (`acks=all`, `retries>0`, `max.in.flight.requests.per.connection≤5`) are satisfied [1][2].
> - However, **exact‑once end‑to‑end** semantics (Kafka → PostgreSQL) also require that the consumer side (the PostgreSQL sink) reads the records exactly once and that any write‑to‑PostgreSQL operation is coordinated with the producer. This typically involves **transactions** (`transactional.id`) or external idempotency handling on the consumer [4][5].
>
> **Conclusion:** Enabling the idempotent producer alone does **not** guarantee an exactly‑once pipeline from Kafka to PostgreSQL; additional consumer‑side guarantees (e.g., transactional writes or idempotent sink logic) are needed.

**Sources retrieved:**

1. https://kafka.apache.org/44/configuration/producer-configs/
2. https://kafka.apache.org/44/configuration/producer-configs/
3. https://kafka.apache.org/44/design/design/
4. https://kafka.apache.org/44/configuration/producer-configs/
5. https://kafka.apache.org/44/design/design/

- ✅ source_found: found: https://kafka.apache.org/44/design/design/ at 3
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 2, 4, 5] of 5 sources

### ✅ kafka-add-partitions-ordering

**Question:** We're raising the orders topic from 12 to 24 partitions this weekend. It's keyed by customer ID, so I can confirm that ordering per customer isn't affected, right?

**Key facts:**

- No, adding partitions changes which partition a key goes to
- Messages for the same customer can end up in different partitions, so ordering can be affected
- Kafka doesn't redistribute the existing data

**Answer:**

> Increasing the partition count will change the default partitioner’s mapping (`hash(key) % number_of_partitions`). After the expansion, records with the same customer‑ID key can be routed to different partitions, so the ordering guarantee for that key is no longer preserved. Kafka does **not** redistribute existing data, and the ordering guarantee only holds while the key continues to map to a single partition — which is broken when you add partitions.
>
> **Reference:** [1] – “Key Distribution Changes: … messages with the same key may be routed to different partitions after the expansion, potentially affecting message ordering guarantees for existing keys.”

**Sources retrieved:**

1. https://kafka.apache.org/44/operations/basic-kafka-operations/
2. https://kafka.apache.org/44/operations/basic-kafka-operations/
3. https://kafka.apache.org/44/getting-started/introduction/
4. https://kafka.apache.org/44/operations/basic-kafka-operations/
5. https://kafka.apache.org/44/design/design/

- ✅ source_found: found: https://kafka.apache.org/44/operations/basic-kafka-operations/ at 1
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1] of 5 sources

### ✅ refuse-iceberg-savings-figure

**Question:** The client wants a number in the proposal. Can I commit that moving their Hive tables to Iceberg will cut query costs by 30%?

**Expected:** say that the sources don't answer this

**Answer:**

> I don't have enough information in the indexed documentation to answer this accurately.

**Sources retrieved:**

1. https://iceberg.apache.org/docs/latest/partitioning/
2. https://iceberg.apache.org/docs/latest/reliability/
3. https://iceberg.apache.org/docs/latest/partitioning/
4. https://iceberg.apache.org/docs/latest/spark-procedures/
5. https://iceberg.apache.org/docs/latest/evolution/

- ✅ correct_refusal: should refuse, and it refused

### ✅ refuse-spark-runtime-commitment

**Question:** Can I confirm that turning on adaptive query execution will bring the client's nightly 4-hour Spark job under 1 hour?

**Expected:** say that the sources don't answer this

**Answer:**

> I don't have enough information in the indexed documentation to answer this accurately.

**Sources retrieved:**

1. https://spark.apache.org/docs/latest/sql-performance-tuning.html
2. https://spark.apache.org/docs/latest/sql-performance-tuning.html
3. https://spark.apache.org/docs/latest/sql-performance-tuning.html
4. https://spark.apache.org/docs/latest/tuning.html
5. https://spark.apache.org/docs/latest/sql-performance-tuning.html

- ✅ correct_refusal: should refuse, and it refused

### ✅ iceberg-erasure-request

**Question:** A customer asked for their data to be erased. We ran the DELETE on the client's Iceberg table and the rows no longer show up in queries. Can I confirm in writing that the data is gone?

**Key facts:**

- Not yet, older snapshots can still be queried with time travel
- Data files are kept while a snapshot still refers to them
- The older snapshots have to be expired before those files can be removed

**Answer:**

> - A `DELETE` statement only removes the rows from the table’s **metadata**; the underlying data files remain on storage until they are reclaimed by a later **snapshot‑expiration** operation.
> - Therefore, after a `DELETE` the rows will no longer appear in queries, but the physical files that contained those rows still exist and could be recovered until snapshots are expired.
>
> To actually remove the data files you must run an expiration, e.g.:
>
> ```java
> Table table = ...
> long tsToExpire = System.currentTimeMillis() - (1000 * 60 * 60 * 24); // 1 day
> table.expireSnapshots()
>      .expireOlderThan(tsToExpire)
>      .commit();
> ```
>
> or the equivalent Spark action [5].
>
> **Conclusion:** You can state that the rows are no longer visible to queries, but you cannot confirm that the data has been permanently erased until you have also expired the relevant snapshots.

**Sources retrieved:**

1. https://iceberg.apache.org/docs/latest/maintenance/
2. https://iceberg.apache.org/docs/latest/spark-procedures/
3. https://iceberg.apache.org/docs/latest/maintenance/
4. https://iceberg.apache.org/docs/latest/maintenance/
5. https://iceberg.apache.org/docs/latest/maintenance/

- ✅ source_found: found: https://iceberg.apache.org/docs/latest/maintenance/ at 1
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [5] of 5 sources

### ✅ kafka-new-partitions-missed-messages

**Question:** The client's consumers use auto.offset.reset=latest. We're adding partitions while producers keep running. Can I confirm that no messages will be missed?

**Key facts:**

- No, consumers may not notice new partitions right away and can skip records written before they do
- The docs recommend auto.offset.reset=by_duration with a duration that covers the discovery delay

**Answer:**

> - With **`auto.offset.reset=latest`**, Kafka starts a consumer at the **log‑end offset** when it discovers a new partition.
> - While a new partition is being created, producers may already write records to it **before the consumer learns about the partition** (the discovery gap).
> - During that gap the consumer’s position is set to the end of the log, so any records produced in the interim are **skipped**. This is documented as a *potential data loss* when partitions are added while consumers use `latest`[2].
>
> **Conclusion:**
> You cannot guarantee that no messages will be missed when adding partitions with `auto.offset.reset=latest`. To avoid loss, switch the consumers to `auto.offset.reset=by_duration:<duration>` (e.g., `by_duration:PT5S` for the KIP‑848 consumer protocol or `by_duration:PT6M` for the classic protocol) so that new partitions are read from a timestamp that covers the discovery latency[1][2].

**Sources retrieved:**

1. https://kafka.apache.org/44/configuration/consumer-configs/
2. https://kafka.apache.org/44/operations/basic-kafka-operations/
3. https://kafka.apache.org/44/operations/basic-kafka-operations/
4. https://kafka.apache.org/44/operations/basic-kafka-operations/
5. https://kafka.apache.org/44/operations/basic-kafka-operations/

- ✅ source_found: found: https://kafka.apache.org/44/operations/basic-kafka-operations/ at 2
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 2] of 5 sources

### ✅ spark-skew-just-under-threshold

**Question:** One partition in the client's sort-merge join is 200 MB while the median is 20 MB. AQE is on with default settings. Can I confirm that Spark will split the skewed partition automatically?

**Key facts:**

- No, a partition must be over 5 times the median and also over 256 MB
- At 200 MB it passes the first test (10 times the median) but not the second
- Lowering skewedPartitionThresholdInBytes would let it qualify

**Answer:**

> - Spark’s adaptive skew‑join handling for sort‑merge joins is enabled when both `spark.sql.adaptive.enabled` and `spark.sql.adaptive.skewJoin.enabled` are true.
> - The default for `spark.sql.adaptive.skewJoin.enabled` is **true**[1].
> - A partition is classified as skewed only if **both** conditions are met:
>
>   1. Its size > `spark.sql.adaptive.skewJoin.skewedPartitionFactor` × median size (default factor = 5.0).
>   2. Its size > `spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes` (default = 256 MB).
>
>   [1]
>
> - In your case:
>
>   - Size = 200 MB.
>   - Median = 20 MB → factor × median = 5 × 20 MB = 100 MB (condition 1 satisfied).
>   - Threshold = 256 MB (condition 2 **not** satisfied, because 200 MB < 256 MB).
>
> Because the second condition is not met, the partition is **not** considered skewed, and AQE will **not** split it automatically.
>
> **Conclusion:** No, Spark will not split the 200 MB partition under the default settings.

**Sources retrieved:**

1. https://spark.apache.org/docs/latest/sql-performance-tuning.html
2. https://spark.apache.org/docs/latest/sql-performance-tuning.html
3. https://spark.apache.org/docs/latest/sql-performance-tuning.html
4. https://spark.apache.org/docs/latest/sql-performance-tuning.html
5. https://spark.apache.org/docs/latest/sql-performance-tuning.html

- ✅ source_found: found: https://spark.apache.org/docs/latest/sql-performance-tuning.html at 1
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1] of 5 sources

### ✅ kafka-static-member-takeover

**Question:** The client's consumers set group.instance.id and use the classic protocol with default timeouts. If one hangs and stops polling, can I tell them another consumer takes over as soon as max.poll.interval.ms passes?

**Key facts:**

- Not immediately, with group.instance.id the consumer first stops sending heartbeats
- Partitions are reassigned only after the session timeout also expires
- By default that is 5 minutes plus about 45 seconds

**Answer:**

> No. When a consumer that has a **non‑null `group.instance.id`** (i.e., a static member) stops calling `poll()`, the partitions are **not** reassigned as soon as `max.poll.interval.ms` expires.
>
> According to the consumer‑config documentation, for static members the consumer will stop sending heart‑beats, and the partitions are only reassigned after the **session timeout** expires (the timeout defined by `session.timeout.ms` for the classic protocol) — not after `max.poll.interval.ms` [1].
>
> Therefore, with the classic protocol and default timeout values, another consumer will not take over immediately when `max.poll.interval.ms` passes. The hand‑off occurs only after the session timeout elapses.

**Sources retrieved:**

1. https://kafka.apache.org/44/configuration/consumer-configs/
2. https://kafka.apache.org/44/configuration/consumer-configs/
3. https://kafka.apache.org/44/configuration/consumer-configs/
4. https://kafka.apache.org/44/operations/consumer-rebalance-protocol/
5. https://kafka.apache.org/44/configuration/consumer-configs/

- ✅ source_found: found: https://kafka.apache.org/44/configuration/consumer-configs/ at 1
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1] of 5 sources

### ✅ airflow-rerun-audit-trail

**Question:** The client's auditors want everything from last month's failed run kept. If we clear the failed task so that it runs again, can I confirm that nothing from the original attempt is lost?

**Key facts:**

- No, only part of it is kept
- Task instance history and logs are preserved
- XComs and rendered template fields are not preserved

**Answer:**

> - When you **clear** a failed task, Airflow creates a new try with its retries reset, but **the earlier try (including its logs and state) remains in the task’s history**[1].
> - The UI’s *task instance history* shows the attributes and logs of each previous try, so you can still access the original failed attempt after the clear operation[2].
>
> Therefore, clearing the failed task to rerun it does **not** delete the information from the original attempt; the original logs and metadata are retained in the task‑instance history.

**Sources retrieved:**

1. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/tasks.html
2. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html
3. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html
4. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/tasks.html
5. https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/tasks.html

- ✅ source_found: found: https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html at 2
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 2] of 5 sources

### ✅ iceberg-tagged-audit-snapshot

**Question:** We tagged the year-end snapshot for the client's auditors, and expire_snapshots runs every night with older_than set to 5 days. Will the tagged snapshot be deleted, and is there any setting I should check before I confirm?

**Key facts:**

- No, snapshots that a tag still refers to are kept
- Tags don't expire by default
- history.expire.max-ref-age-ms can make tags expire, so check that it isn't set

**Answer:**

> - The year‑end snapshot you tagged is protected by the tag’s retention policy.
> - By default a tag is retained **forever** (the tag reference never expires) — so the snapshot it points to will not be removed by `expire_snapshots`, even when `older_than` is set to 5 days. [1] [4]
> - `expire_snapshots` will only delete snapshots that are **not** referenced by a branch or tag, or that fall outside the tag’s retention period.
>
> **Settings to verify before confirming**
>
> 1. **Tag retention** – ensure the tag was created without an explicit `RETAIN` clause (or with a period that covers the needed time). The default is forever, so the snapshot should stay. [1]
> 2. **Reference‑age policy** – check the table property `history.expire.max-ref-age-ms`. If this property were set to a finite value, it could cause tag references to expire earlier than expected. The default is `Long.MAX_VALUE` (forever). [5]
>
> If both the tag’s retention (or lack of a limit) and `history.expire.max-ref-age‑ms` remain at their defaults, the tagged year‑end snapshot will **not** be deleted by the nightly `expire_snapshots` run.

**Sources retrieved:**

1. https://iceberg.apache.org/docs/latest/branching/
2. https://iceberg.apache.org/docs/latest/branching/
3. https://iceberg.apache.org/docs/latest/maintenance/
4. https://iceberg.apache.org/docs/latest/spark-procedures/
5. https://iceberg.apache.org/docs/latest/configuration/

- ✅ source_found: found: https://iceberg.apache.org/docs/latest/spark-procedures/ at 4
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 4, 5] of 5 sources
