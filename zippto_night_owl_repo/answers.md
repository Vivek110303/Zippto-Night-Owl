# Answer table

Run `sql/01_clean.sql` first.

## Q1

**Answer:** 316,981

```sql
SELECT count(*) delivered_orders FROM orders;
```

## Q2

**Answer:** Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52 (Rs)

```sql
SELECT city, round(sum(gmv),2) gmv, round(sum(refund),2) refunds, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

## Q3

**Answer:** 16.89%

```sql
SELECT round(100.0*avg(night::INT),2) night_share_pct, count(*) FILTER (night) night_orders, count(*) orders FROM orders WHERE since_launch;
```

## Q4

**Answer:** Night Rs 475.08; day Rs 575.30

```sql
SELECT night, round(avg(gmv),2) aov FROM orders WHERE since_launch GROUP BY night ORDER BY night;
```

## Q5

**Answer:** Night 80.31%; day 66.58%

```sql
SELECT night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) on_time_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night;
```

## Q6

**Answer:** Night Rs -21.52; day Rs 97.17

```sql
WITH t AS (SELECT night, sum(cm) cm, count(*) n, sum(refund) refund FROM orders WHERE since_launch GROUP BY night),
e AS (SELECT coalesce(sum(cost),0) c FROM empty_nights)
SELECT night, round((cm - CASE WHEN night THEN c ELSE 0 END)/n,2) cm_per_order,
  round((cm - 0.22*refund - CASE WHEN night THEN c ELSE 0 END)/n,2) if_refunded_margin_reversed,
  round((cm - refund - CASE WHEN night THEN c ELSE 0 END)/n,2) if_full_refund_deducted
FROM t, e ORDER BY night;
```

## Q7

**Answer:** Hyderabad (Rs -52.14)

```sql
SELECT city, round((sum(cm) - coalesce((SELECT sum(cost) FROM empty_nights x WHERE x.city=o.city),0))/count(*),2) night_cm_per_order
FROM orders o WHERE since_launch AND night GROUP BY city ORDER BY 2;
```

## Q8

**Answer:** 85.72% (7,687 of 8,968)

```sql
SELECT round(100.0*avg((n>=2)::INT),2) repeat_pct, count(*) night_customers, count(*) FILTER (n>=2) repeaters
FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND night GROUP BY 1);
```

## Q9

**Answer:** Night 2.719%; day 1.810%

```sql
SELECT night, round(100*sum(refund)/sum(gmv),3) refund_rate_pct FROM orders WHERE since_launch GROUP BY night ORDER BY night;
```

## Q10

**Answer:** 3,702

```sql
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) duplicate_rows_removed;
```

## Q11

**Answer:** 102,224

```sql
SELECT count(*) utc_raw_rows FROM raw WHERE created_at LIKE '%Z';
```

## Q12

**Answer:** Free 0.7467; control 0.6501; lift +14.85%

```sql
WITH a AS (SELECT experiment_group grp, count(*) users FROM 'data/experiment_assignment.csv' GROUP BY 1),
n AS (SELECT grp, count(*) orders FROM orders WHERE night AND since_launch GROUP BY 1),
r AS (SELECT grp, users, orders, orders*1.0/users per_user FROM a JOIN n USING(grp))
SELECT *, round(100*(per_user/(SELECT per_user FROM r WHERE grp='control')-1),2) lift_pct FROM r ORDER BY grp;
```

