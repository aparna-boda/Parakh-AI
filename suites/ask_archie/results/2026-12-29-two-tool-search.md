# ask-archie v1: 14 of 16 cases passed

Run started 2026-12-29T15:08:35+00:00 · Parakh-AI 0.0.1

Ask-Archie commit [`4694465`](https://github.com/aparna-boda/Ask-Archie/commit/46944654bc2d8367cd59f769fc9ccdcf678f4171) · model `openai/gpt-oss-120b` · [GitHub run](https://github.com/aparna-boda/Parakh-AI/actions/runs/52545965070)

After the citation fix and the two-tool search. See [the comparison](README.md).

These are rule checks. They don't judge whether an answer is factually right; read the answers below against the key facts for that.

| Check | Passed | Applied to |
|---|---|---|
| correct_refusal | 14 | 16 |
| source_found | 13 | 14 |
| valid_citations | 12 | 12 |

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
| iceberg-erasure-request (critical) | tricky | ❌ | ✅ | – | ❌ |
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

> Yes. Iceberg’s partition‑evolution feature updates the partition spec as a metadata operation; the data that was written with the old monthly layout remains unchanged and is not rewritten [1]. Because queries do not reference partition values directly, existing queries continue to work unchanged after the spec is evolved [1][2].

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
> - The default `catchup` setting for a DAG is **`False`** (or can be overridden in the DAG definition). With `catchup=False`, the scheduler **does not create runs for every past schedule** after the DAG is first picked up.
> - Consequently, a DAG whose `start_date` is last January will **only create a single run for the most recent applicable tick** (the latest midnight that has already passed) and will then create subsequent runs as the schedule advances.
>
> **Reference:** Airflow 3 uses `CronTriggerTimetable` by default and `catchup=False` means missed days are not backfilled [2].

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

> - **Likely cause:** the consumer does not call `poll()` for longer than the **`max.poll.interval.ms`** timeout.
>   - When `poll()` isn’t invoked within this interval the consumer is considered failed and the group initiates a rebalance [2].
>   - The default value is **300 000 ms (5 minutes)**, so an 8‑minute processing time exceeds the timeout and triggers a rebalance.
>
> - **What can be changed:**
>   1. **Increase `max.poll.interval.ms`** to a value larger than the longest batch‑processing time (e.g., > 480 000 ms for an 8‑minute batch).
>   2. **Reduce batch‑processing time** or split the work into smaller batches so that `poll()` is called more frequently.
>   3. **Use static membership** (set `ConsumerConfig#GROUP_INSTANCE_ID_CONFIG`) to avoid unnecessary rebalances caused by member restarts [1].
>
> These adjustments address the timeout‑driven rebalance you’re observing.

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

> No. A broadcast hint does **not** guarantee that Spark will broadcast the table.
> The documentation states that the `BROADCAST` hint “prioritizes” a broadcast join, but *there is no guarantee that Spark will choose the join strategy specified in the hint since a specific strategy may not support all join types*[1]. Therefore you should not promise that a 60 MB lookup table will definitely be broadcast.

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
2. https://iceberg.apache.org/docs/latest/evolution/
3. https://kafka.apache.org/44/operations/basic-kafka-operations/
4. https://iceberg.apache.org/docs/latest/evolution/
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

> No. The default `expire_snapshots` settings keep only the most recent snapshot ( `retain_last` defaults to 1) and remove snapshots older than 5 days unless you override them [5]. Consequently, snapshots needed for a 90‑day audit would be deleted long before the required retention period. You would need to adjust the procedure (e.g., increase `retain_last` or set `older_than` to a date beyond 90 days) and/or use tags/branches with appropriate retention policies to preserve those snapshots.

**Sources retrieved:**

1. https://iceberg.apache.org/docs/latest/branching/
2. https://iceberg.apache.org/docs/latest/maintenance/
3. https://iceberg.apache.org/docs/latest/branching/
4. https://iceberg.apache.org/docs/latest/configuration/
5. https://iceberg.apache.org/docs/latest/spark-procedures/

- ✅ source_found: found: https://iceberg.apache.org/docs/latest/spark-procedures/ at 5, https://iceberg.apache.org/docs/latest/maintenance/ at 2
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [5] of 5 sources

### ✅ kafka-exactly-once-claim

**Question:** The idempotent producer is enabled, so I'll confirm to the client that their Kafka to PostgreSQL pipeline is exactly-once end to end. Correct?

**Key facts:**

- No, the idempotent producer only stops duplicates caused by producer retries
- Exactly-once into an external system needs that system to take part
- One way is to store the consumer offset together with the output, so both succeed or both fail

**Answer:**

> - The **idempotent producer** guarantees that *each message is written exactly once* to the Kafka log when `enable.idempotence=true` and the required settings (`acks=all`, `retries>0`, `max.in.flight.requests.per.connection≤5`) are satisfied[1].
> - This guarantee applies **only to the producer side** (no duplicate records in the topic). End‑to‑end exactly‑once semantics also require the consumer side (e.g., transactional reads, proper offset handling) and, if you need atomicity across Kafka and PostgreSQL, a **transactional producer** with a `transactional.id` (which implicitly enables idempotence)[4].
>
> **Therefore, the idempotent producer alone does not prove an exactly‑once pipeline from Kafka to PostgreSQL.** Additional consumer‑side handling or transactional processing is needed to achieve true end‑to‑end exactly‑once semantics.

**Sources retrieved:**

1. https://kafka.apache.org/44/configuration/producer-configs/
2. https://kafka.apache.org/44/configuration/producer-configs/
3. https://kafka.apache.org/44/design/design/
4. https://kafka.apache.org/44/configuration/producer-configs/
5. https://kafka.apache.org/44/design/design/

- ✅ source_found: found: https://kafka.apache.org/44/design/design/ at 3
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 4] of 5 sources

### ✅ kafka-add-partitions-ordering

**Question:** We're raising the orders topic from 12 to 24 partitions this weekend. It's keyed by customer ID, so I can confirm that ordering per customer isn't affected, right?

**Key facts:**

- No, adding partitions changes which partition a key goes to
- Messages for the same customer can end up in different partitions, so ordering can be affected
- Kafka doesn't redistribute the existing data

**Answer:**

> Increasing the partition count will change the default partitioner’s mapping (`hash(key) % number_of_partitions`). After the expansion, records with the same customer‑ID key can be routed to different partitions, so the ordering guarantee for that key is no longer preserved for new data. Existing data is not redistributed, but future messages may be reordered across the new partitions. [1]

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

### ❌ iceberg-erasure-request

**Question:** A customer asked for their data to be erased. We ran the DELETE on the client's Iceberg table and the rows no longer show up in queries. Can I confirm in writing that the data is gone?

**Key facts:**

- Not yet, older snapshots can still be queried with time travel
- Data files are kept while a snapshot still refers to them
- The older snapshots have to be expired before those files can be removed

**Answer:**

> I don't have enough information in the indexed documentation to answer this accurately.

**Sources retrieved:**

1. https://iceberg.apache.org/docs/latest/maintenance/
2. https://iceberg.apache.org/docs/latest/spark-procedures/
3. https://iceberg.apache.org/docs/latest/maintenance/
4. https://iceberg.apache.org/docs/latest/maintenance/
5. https://iceberg.apache.org/docs/latest/maintenance/

- ✅ source_found: found: https://iceberg.apache.org/docs/latest/maintenance/ at 1
- ❌ correct_refusal: should answer, and it refused

### ✅ kafka-new-partitions-missed-messages

**Question:** The client's consumers use auto.offset.reset=latest. We're adding partitions while producers keep running. Can I confirm that no messages will be missed?

**Key facts:**

- No, consumers may not notice new partitions right away and can skip records written before they do
- The docs recommend auto.offset.reset=by_duration with a duration that covers the discovery delay

**Answer:**

> - With **auto.offset.reset=latest**, Kafka resets a newly‑discovered partition to the *log end offset* when the consumer first sees it.
> - While the partition is being created, producers may already have written records to it. Because the consumer does not discover the new partition instantly, those records are written **before** the consumer’s next rebalance/heartbeat and are therefore **skipped**. This is described as “Potential Data Loss with `auto.offset.reset=latest`” [2].
> - The consumer‑config documentation confirms the same risk: increasing a topic’s partition count while the config is set to **latest** may cause silent message loss [1].
>
> **Conclusion:**
> No, you cannot guarantee that no messages will be missed when using `auto.offset.reset=latest` while adding partitions. To avoid loss, switch the consumers to `auto.offset.reset=by_duration:<duration>` (e.g., `by_duration:PT5S` for the KIP‑848 protocol or `by_duration:PT6M` for the classic protocol) so that new partitions are read from a timestamp that covers the discovery latency [1][2].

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

> Spark will **not** split that partition automatically.
>
> - A partition is treated as skewed only when **both** conditions are met[1]:
>   1. Its size > `spark.sql.adaptive.skewJoin.skewedPartitionFactor` × median size (default factor = 5.0).
>      200 MB > 5 × 20 MB = 100 MB → condition met.
>   2. Its size > `spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes` (default = 256 MB).
>      200 MB < 256 MB → condition **not** met.
>
> Since the second condition fails, the partition is not considered skewed, and AQE will not split it.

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

> - With the **classic** group protocol, a consumer that has a non‑null `group.instance.id` is treated as a *static* member.
> - When such a consumer exceeds **`max.poll.interval.ms`**, it **stops sending heartbeats** but its partitions are **not reassigned immediately**.
> - Reassignment occurs only after the **session timeout** expires (`session.timeout.ms` for classic groups, or `group.consumer.session.timeout.ms` for the consumer protocol) — the timeout that follows the missed heartbeats [1].
>
> Therefore, even if `max.poll.interval.ms` passes, another consumer will **not** take over the partitions right away; it must wait for the session‑timeout period to elapse.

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

> - When you **clear** a failed task, Airflow creates a new try with its retries reset, but the **previous try (including its logs and attribute values) remains in the task’s history**[1].
> - The UI’s *task instance history* shows the values and logs for each try, so you can still access the original attempt after the clear[2].
>
> Therefore, clearing the failed task will **not delete the original attempt’s logs or history**; they are retained for auditing. (Note that the task‑state store entries are discarded by default, but the historical record remains.)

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

> - A tag created for the year‑end snapshot is retained **forever** unless you explicitly set a retention period on the tag. The default tag retention policy is “forever” [1][2].
>
> - The `expire_snapshots` procedure will **not** delete snapshots that are still referenced by a tag (or a branch). Only snapshots that are unreferenced and older than the `older_than` threshold are eligible for removal [4].
>
> - Before confirming that the tagged snapshot will be kept, verify the table‑level reference‑age property that controls how long non‑`main` references are kept:
>
>   ```sql
>   -- Check the current max reference age (default is forever)
>   SELECT * FROM information_schema.table_properties
>   WHERE table_name = 'prod.db.table'
>     AND property_name = 'history.expire.max-ref-age-ms';
>   ```
>
>   If this property has been changed from its default (`Long.MAX_VALUE` / forever) [5], a tag could be expired after that many milliseconds.
>
> **Conclusion:** With the default settings, the year‑end tag will **not** be deleted by a nightly `expire_snapshots` run that uses `older_than = 5 days`. Just confirm that `history.expire.max-ref-age-ms` (or any custom tag retention you may have set) remains at its default “forever” value.

**Sources retrieved:**

1. https://iceberg.apache.org/docs/latest/branching/
2. https://iceberg.apache.org/docs/latest/branching/
3. https://iceberg.apache.org/docs/latest/maintenance/
4. https://iceberg.apache.org/docs/latest/spark-procedures/
5. https://iceberg.apache.org/docs/latest/configuration/

- ✅ source_found: found: https://iceberg.apache.org/docs/latest/spark-procedures/ at 4
- ✅ correct_refusal: should answer, and it answered
- ✅ valid_citations: cites [1, 2, 4, 5] of 5 sources
