# Checking index storage size in OpenSearch

## Query

```
GET tenant-1-jaeger-span-*/_stats/store
GET tenant-2-jaeger-span-*/_stats/store
```

## Example response (tenant-1)

```json
{
  "_shards": {
    "total": 5,
    "successful": 5,
    "failed": 0
  },
  "_all": {
    "primaries": {
      "store": {
        "size_in_bytes": 17789332,
        "reserved_in_bytes": 0
      }
    },
    "total": {
      "store": {
        "size_in_bytes": 17789332,
        "reserved_in_bytes": 0
      }
    }
  },
  "indices": {
    "tenant-1-jaeger-span-2026-07-26": {
      "uuid": "bUN14gqqQ8SL4UYvqq8Bzg",
      "primaries": {
        "store": {
          "size_in_bytes": 17789332,
          "reserved_in_bytes": 0
        }
      },
      "total": {
        "store": {
          "size_in_bytes": 17789332,
          "reserved_in_bytes": 0
        }
      }
    }
  }
}
```

`17789332` bytes ≈ 16.97 MiB for the `2026-07-26` daily span index. `tenant-2-jaeger-span-*` returned no entries under `indices` — no spans have landed for tenant-2 yet.

## Reading the response

- `indices.<name>.primaries.store.size_in_bytes` — size of that index's primary shards.
- `indices.<name>.total.store.size_in_bytes` — primaries + replicas. With `replicas: 0` (per `values/jaeger-1.yaml` / `jaeger-2.yaml`), primaries and total are always equal here.
- `_all.*` — the same two numbers summed across every index the pattern matched (useful when the wildcard spans multiple daily indices, since Jaeger rolls span/service/dependency/sampling indices over daily).
- `_shards.total` — shard count, not size; 5 here because `values/jaeger-1.yaml` sets `spans.shards: 5`.

## Human-readable shortcut

Append `?human=true` to skip the byte-math:

```
GET tenant-1-jaeger-span-*/_stats/store?human=true
```

## Per-tenant total across all doc types

Jaeger writes four index types per tenant (`span`, `service`, `dependencies`, `sampling`). To get one number for everything a tenant has stored:

```
GET tenant-1-jaeger-*/_stats/store
```
