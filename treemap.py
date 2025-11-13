"""
TreeMap implementation backed by a red-black tree.

The goal is to provide an ordered mapping data structure similar in spirit
to Java's TreeMap or the ``sortedcontainers`` package, but implemented from
scratch with no third-party dependencies. The map maintains keys in sorted
order and offers log-time complexity for inserts, lookups, deletions and
navigation helpers such as ``floor_key`` and ``ceiling_key``.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator, MutableMapping
from dataclasses import dataclass
from typing import Generic, Optional, TypeVar, overload

K = TypeVar("K")
V = TypeVar("V")


_RED = True
_BLACK = False


@dataclass(slots=True)
class _Node(Generic[K, V]):
    key: K
    value: V
    color: bool = _RED
    parent: Optional["_Node[K, V]"] = None
    left: Optional["_Node[K, V]"] = None
    right: Optional["_Node[K, V]"] = None

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        color = "R" if self.color == _RED else "B"
        return f"_Node({self.key!r}, {self.value!r}, {color})"


_MISSING = object()


class TreeMap(MutableMapping[K, V]):
    """
    Ordered map based on a red-black tree.

    The implementation follows the classical algorithms described in
    ``Introduction to Algorithms`` (CLRS) and mirrors the semantics of
    ``dict`` where applicable, while adding ordered-map specific helpers.
    """

    def __init__(self, iterable: Optional[Iterable[tuple[K, V]]] = None) -> None:
        self._root: Optional[_Node[K, V]] = None
        self._size = 0
        if iterable is not None:
            for key, value in iterable:
                self[key] = value

    # --- Public API: MutableMapping interface ---------------------------------

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[K]:
        yield from self._inorder_keys(self._root)

    def __contains__(self, key: object) -> bool:
        return self._find_node(key) is not None  # type: ignore[arg-type]

    def __getitem__(self, key: K) -> V:
        node = self._find_node(key)
        if node is None:
            raise KeyError(key)
        return node.value

    def __setitem__(self, key: K, value: V) -> None:
        self._insert(key, value)

    def __delitem__(self, key: K) -> None:
        if self.pop(key, _MISSING) is _MISSING:
            raise KeyError(key)

    # --- Convenience wrappers --------------------------------------------------

    def get(self, key: K, default: Optional[V] = None) -> Optional[V]:
        node = self._find_node(key)
        return node.value if node is not None else default

    def setdefault(self, key: K, default: V) -> V:
        node = self._find_node(key)
        if node is not None:
            return node.value
        self._insert(key, default)
        return default

    @overload
    def pop(self, key: K) -> V: ...

    @overload
    def pop(self, key: K, default: V) -> V: ...

    def pop(self, key: K, default: object = _MISSING) -> V:
        node = self._find_node(key)
        if node is None:
            if default is _MISSING:
                raise KeyError(key)
            return default  # type: ignore[return-value]
        value = node.value
        self._delete_node(node)
        self._size -= 1
        return value

    def popitem(self, *, last: bool = True) -> tuple[K, V]:
        if self._root is None:
            raise KeyError("popitem(): TreeMap is empty")
        node = self._maximum(self._root) if last else self._minimum(self._root)
        assert node is not None
        key, value = node.key, node.value
        self._delete_node(node)
        self._size -= 1
        return key, value

    def clear(self) -> None:
        self._root = None
        self._size = 0

    def keys(self) -> Iterator[K]:
        return iter(self)

    def values(self) -> Iterator[V]:
        for node in self._inorder_nodes(self._root):
            yield node.value

    def items(self) -> Iterator[tuple[K, V]]:
        for node in self._inorder_nodes(self._root):
            yield node.key, node.value

    # --- Ordered navigation helpers -------------------------------------------

    def first_key(self) -> K:
        if self._root is None:
            raise KeyError("first_key(): TreeMap is empty")
        return self._minimum(self._root).key  # type: ignore[return-value]

    def last_key(self) -> K:
        if self._root is None:
            raise KeyError("last_key(): TreeMap is empty")
        return self._maximum(self._root).key  # type: ignore[return-value]

    def floor_key(self, key: K) -> K:
        node = self._floor_node(key)
        if node is None:
            raise KeyError(key)
        return node.key

    def ceiling_key(self, key: K) -> K:
        node = self._ceiling_node(key)
        if node is None:
            raise KeyError(key)
        return node.key

    def lower_key(self, key: K) -> K:
        node = self._floor_node(key)
        if node is None or node.key == key:
            node = self._predecessor_node(node)
        if node is None:
            raise KeyError(key)
        return node.key

    def higher_key(self, key: K) -> K:
        node = self._ceiling_node(key)
        if node is None or node.key == key:
            node = self._successor_node(node)
        if node is None:
            raise KeyError(key)
        return node.key

    # --- Internal helpers: search ---------------------------------------------

    def _find_node(self, key: K | object) -> Optional[_Node[K, V]]:
        current = self._root
        while current is not None:
            if key == current.key:
                return current
            if key < current.key:  # type: ignore[operator]
                current = current.left
            else:
                current = current.right
        return None

    def _floor_node(self, key: K) -> Optional[_Node[K, V]]:
        current = self._root
        candidate = None
        while current is not None:
            if key == current.key:
                return current
            if key < current.key:
                current = current.left
            else:
                candidate = current
                current = current.right
        return candidate

    def _ceiling_node(self, key: K) -> Optional[_Node[K, V]]:
        current = self._root
        candidate = None
        while current is not None:
            if key == current.key:
                return current
            if key < current.key:
                candidate = current
                current = current.left
            else:
                current = current.right
        return candidate

    # --- Internal helpers: rotations and fixes --------------------------------

    def _insert(self, key: K, value: V) -> None:
        parent: Optional[_Node[K, V]] = None
        current = self._root
        while current is not None:
            parent = current
            if key == current.key:
                current.value = value
                return
            current = current.left if key < current.key else current.right  # type: ignore[operator]

        new_node = _Node(key=key, value=value, parent=parent)
        if parent is None:
            self._root = new_node
        elif key < parent.key:  # type: ignore[operator]
            parent.left = new_node
        else:
            parent.right = new_node

        self._insert_fixup(new_node)
        self._size += 1

    def _insert_fixup(self, node: _Node[K, V]) -> None:
        while node is not self._root and self._color_of(node.parent) == _RED:
            parent = node.parent
            grandparent = parent.parent if parent else None
            if parent is grandparent.left:  # type: ignore[union-attr]
                uncle = grandparent.right if grandparent else None
                if self._color_of(uncle) == _RED:
                    self._set_color(parent, _BLACK)
                    self._set_color(uncle, _BLACK)
                    self._set_color(grandparent, _RED)
                    node = grandparent
                else:
                    if node is parent.right:
                        node = parent
                        self._rotate_left(node)
                        parent = node.parent
                        grandparent = parent.parent if parent else None
                    self._set_color(parent, _BLACK)
                    self._set_color(grandparent, _RED)
                    if grandparent:
                        self._rotate_right(grandparent)
            else:
                uncle = grandparent.left if grandparent else None
                if self._color_of(uncle) == _RED:
                    self._set_color(parent, _BLACK)
                    self._set_color(uncle, _BLACK)
                    self._set_color(grandparent, _RED)
                    node = grandparent
                else:
                    if node is parent.left:
                        node = parent
                        self._rotate_right(node)
                        parent = node.parent
                        grandparent = parent.parent if parent else None
                    self._set_color(parent, _BLACK)
                    self._set_color(grandparent, _RED)
                    if grandparent:
                        self._rotate_left(grandparent)
        if self._root:
            self._root.color = _BLACK

    def _delete_node(self, node: _Node[K, V]) -> None:
        y = node
        y_original_color = y.color
        if node.left is None:
            x = node.right
            parent = node.parent
            self._transplant(node, node.right)
        elif node.right is None:
            x = node.left
            parent = node.parent
            self._transplant(node, node.left)
        else:
            y = self._minimum(node.right)
            y_original_color = y.color
            x = y.right
            if y.parent is node:
                parent = y
                if x:
                    x.parent = y
            else:
                parent = y.parent
                self._transplant(y, y.right)
                y.right = node.right
                if y.right:
                    y.right.parent = y
            self._transplant(node, y)
            y.left = node.left
            if y.left:
                y.left.parent = y
            y.color = node.color
            parent = y

        if y_original_color == _BLACK:
            self._delete_fixup(x, parent)

    def _delete_fixup(
        self, node: Optional[_Node[K, V]], parent: Optional[_Node[K, V]]
    ) -> None:
        while (node is not self._root) and self._color_of(node) == _BLACK:
            if parent is None:
                break
            if node is parent.left:
                sibling = parent.right
                if self._color_of(sibling) == _RED:
                    self._set_color(sibling, _BLACK)
                    self._set_color(parent, _RED)
                    self._rotate_left(parent)
                    sibling = parent.right
                if (
                    self._color_of(self._left_of(sibling)) == _BLACK
                    and self._color_of(self._right_of(sibling)) == _BLACK
                ):
                    self._set_color(sibling, _RED)
                    node = parent
                    parent = node.parent
                else:
                    if self._color_of(self._right_of(sibling)) == _BLACK:
                        self._set_color(self._left_of(sibling), _BLACK)
                        self._set_color(sibling, _RED)
                        if sibling:
                            self._rotate_right(sibling)
                            sibling = parent.right
                    self._set_color(sibling, self._color_of(parent))
                    self._set_color(parent, _BLACK)
                    self._set_color(self._right_of(sibling), _BLACK)
                    self._rotate_left(parent)
                    node = self._root
                    parent = None
            else:
                sibling = parent.left
                if self._color_of(sibling) == _RED:
                    self._set_color(sibling, _BLACK)
                    self._set_color(parent, _RED)
                    self._rotate_right(parent)
                    sibling = parent.left
                if (
                    self._color_of(self._left_of(sibling)) == _BLACK
                    and self._color_of(self._right_of(sibling)) == _BLACK
                ):
                    self._set_color(sibling, _RED)
                    node = parent
                    parent = node.parent
                else:
                    if self._color_of(self._left_of(sibling)) == _BLACK:
                        self._set_color(self._right_of(sibling), _BLACK)
                        self._set_color(sibling, _RED)
                        if sibling:
                            self._rotate_left(sibling)
                            sibling = parent.left
                    self._set_color(sibling, self._color_of(parent))
                    self._set_color(parent, _BLACK)
                    self._set_color(self._left_of(sibling), _BLACK)
                    self._rotate_right(parent)
                    node = self._root
                    parent = None
        if node is not None:
            node.color = _BLACK
        if self._root is not None:
            self._root.color = _BLACK

    # --- Internal helpers: structure adjustments ------------------------------

    def _rotate_left(self, node: _Node[K, V]) -> None:
        pivot = node.right
        if pivot is None:
            return
        node.right = pivot.left
        if pivot.left:
            pivot.left.parent = node
        pivot.parent = node.parent
        if node.parent is None:
            self._root = pivot
        elif node is node.parent.left:
            node.parent.left = pivot
        else:
            node.parent.right = pivot
        pivot.left = node
        node.parent = pivot

    def _rotate_right(self, node: _Node[K, V]) -> None:
        pivot = node.left
        if pivot is None:
            return
        node.left = pivot.right
        if pivot.right:
            pivot.right.parent = node
        pivot.parent = node.parent
        if node.parent is None:
            self._root = pivot
        elif node is node.parent.right:
            node.parent.right = pivot
        else:
            node.parent.left = pivot
        pivot.right = node
        node.parent = pivot

    def _transplant(
        self, target: _Node[K, V], replacement: Optional[_Node[K, V]]
    ) -> None:
        if target.parent is None:
            self._root = replacement
        elif target is target.parent.left:
            target.parent.left = replacement
        else:
            target.parent.right = replacement
        if replacement is not None:
            replacement.parent = target.parent

    # --- Internal helpers: node accessors -------------------------------------

    def _color_of(self, node: Optional[_Node[K, V]]) -> bool:
        return _BLACK if node is None else node.color

    def _set_color(self, node: Optional[_Node[K, V]], color: bool) -> None:
        if node is not None:
            node.color = color

    def _left_of(self, node: Optional[_Node[K, V]]) -> Optional[_Node[K, V]]:
        return None if node is None else node.left

    def _right_of(self, node: Optional[_Node[K, V]]) -> Optional[_Node[K, V]]:
        return None if node is None else node.right

    def _minimum(self, node: _Node[K, V]) -> _Node[K, V]:
        current = node
        while current.left is not None:
            current = current.left
        return current

    def _maximum(self, node: _Node[K, V]) -> _Node[K, V]:
        current = node
        while current.right is not None:
            current = current.right
        return current

    def _predecessor_node(
        self, node: Optional[_Node[K, V]]
    ) -> Optional[_Node[K, V]]:
        if node is None:
            return None
        if node.left is not None:
            return self._maximum(node.left)
        current = node
        parent = current.parent
        while parent is not None and current is parent.left:
            current = parent
            parent = parent.parent
        return parent

    def _successor_node(
        self, node: Optional[_Node[K, V]]
    ) -> Optional[_Node[K, V]]:
        if node is None:
            return None
        if node.right is not None:
            return self._minimum(node.right)
        current = node
        parent = current.parent
        while parent is not None and current is parent.right:
            current = parent
            parent = parent.parent
        return parent

    def _inorder_nodes(
        self, node: Optional[_Node[K, V]]
    ) -> Iterator[_Node[K, V]]:
        if node is None:
            return
        yield from self._inorder_nodes(node.left)
        yield node
        yield from self._inorder_nodes(node.right)

    def _inorder_keys(self, node: Optional[_Node[K, V]]) -> Iterator[K]:
        for n in self._inorder_nodes(node):
            yield n.key

    # --- Representation helpers -----------------------------------------------

    def __repr__(self) -> str:  # pragma: no cover - human readable
        items_repr = ", ".join(f"{k!r}: {v!r}" for k, v in self.items())
        return f"TreeMap({{{items_repr}}})"
