import random

import pytest

from treemap import TreeMap


def test_insertion_and_iteration_sorted() -> None:
    items = [(5, "five"), (2, "two"), (8, "eight"), (1, "one"), (3, "three")]
    tree = TreeMap(items)
    assert list(tree.keys()) == [1, 2, 3, 5, 8]
    assert list(tree.values()) == ["one", "two", "three", "five", "eight"]
    assert list(tree.items()) == [
        (1, "one"),
        (2, "two"),
        (3, "three"),
        (5, "five"),
        (8, "eight"),
    ]


def test_overwrite_and_len() -> None:
    tree = TreeMap([(1, "one"), (2, "two"), (3, "three")])
    assert len(tree) == 3
    tree[2] = "TWO"
    assert tree[2] == "TWO"
    assert len(tree) == 3


def test_deletion_cases() -> None:
    tree = TreeMap((i, str(i)) for i in range(10))
    del tree[0]  # delete leaf
    del tree[5]  # delete internal node
    del tree[9]  # delete root successor
    assert len(tree) == 7
    assert list(tree.keys()) == [1, 2, 3, 4, 6, 7, 8]
    with pytest.raises(KeyError):
        del tree[42]


def test_floor_and_ceiling() -> None:
    tree = TreeMap((value, str(value)) for value in [10, 20, 30, 40])
    assert tree.floor_key(25) == 20
    assert tree.ceiling_key(25) == 30
    assert tree.floor_key(10) == 10
    assert tree.ceiling_key(40) == 40
    with pytest.raises(KeyError):
        tree.floor_key(5)
    with pytest.raises(KeyError):
        tree.ceiling_key(45)


def test_higher_and_lower() -> None:
    tree = TreeMap((value, str(value)) for value in [10, 20, 30, 40])
    assert tree.lower_key(30) == 20
    assert tree.higher_key(30) == 40
    with pytest.raises(KeyError):
        tree.lower_key(10)
    with pytest.raises(KeyError):
        tree.higher_key(40)


def test_pop_and_popitem() -> None:
    tree = TreeMap((i, str(i)) for i in range(5))
    assert tree.pop(2) == "2"
    assert len(tree) == 4
    assert tree.pop(99, "missing") == "missing"
    first_key, first_value = tree.popitem(last=False)
    assert first_key == 0
    assert first_value == "0"
    last_key, last_value = tree.popitem()
    assert last_key == 4
    assert last_value == "4"
    tree.clear()
    with pytest.raises(KeyError):
        tree.popitem()


def test_random_operations_consistency() -> None:
    tree = TreeMap()
    oracle: dict[int, int] = {}
    ops = list(range(100))
    for key in ops:
        value = random.randint(0, 1000)
        tree[key] = value
        oracle[key] = value
    random.shuffle(ops)
    for key in ops[:30]:
        assert tree[key] == oracle[key]
    for key in ops[30:60]:
        del tree[key]
        del oracle[key]
    assert len(tree) == len(oracle)
    assert list(tree.keys()) == sorted(oracle.keys())
    for key, value in tree.items():
        assert oracle[key] == value
