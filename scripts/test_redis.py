
from uuid import uuid4

from predictops.cache.redis_client import (
    check_redis_connection,
    get_redis_client,
)


def main() -> None:
    client = get_redis_client()

    try:
        print("Redis connected:", check_redis_connection())

        test_key = f"predictops:test:{uuid4()}"

        client.set(test_key, "hello", ex=60)

        value = client.get(test_key)

        print("Stored value:", value)
        print("TTL:", client.ttl(test_key))

        client.delete(test_key)

        print("Test key deleted:", client.exists(test_key) == 0)

    finally:
        client.close()


if __name__ == "__main__":
    main()
