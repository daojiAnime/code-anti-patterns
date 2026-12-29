<!-- COMPILED-REFERENCE: id=clippy-anti-patterns | kind=clippy_explain | origin=cargo clippy --explain (Rust Official Clippy Lint Catalog) | license=MIT OR Apache-2.0 | sha256=4c90fb6741897019e180019e14b1c8ff320db7a4bac93da789a83492e97e2716 -->

# Rust Clippy Production Anti-Pattern Lints (Error Handling, Async Locks, Ownership, Safety)

---

## `clippy::unwrap_used`

### What it does
Checks for `.unwrap()` or `.unwrap_err()` calls on `Result`s and `.unwrap()` call on `Option`s.

### Why restrict this?
It is better to handle the `None` or `Err` case,
or at least call `.expect(_)` with a more helpful message. Still, for a lot of
quick-and-dirty code, `unwrap` is a good choice, which is why this lint is
`Allow` by default.

`result.unwrap()` will let the thread panic on `Err` values.
Normally, you want to implement more sophisticated error handling,
and propagate errors upwards with `?` operator.

Even if you want to panic on errors, not all `Error`s implement good
messages on display. Therefore, it may be beneficial to look at the places
where they may get displayed. Activate this lint to do just that.

### Examples
```rust
option.unwrap();
result.unwrap();
```

Use instead:
```rust
option.expect("more helpful message");
result.expect("more helpful message");
```

If [expect_used](#expect_used) is enabled, instead:
```rust
option?;

// or

result?;
```

---

## `clippy::expect_used`

### What it does
Checks for `.expect()` or `.expect_err()` calls on `Result`s and `.expect()` call on `Option`s.

### Why restrict this?
Usually it is better to handle the `None` or `Err` case.
Still, for a lot of quick-and-dirty code, `expect` is a good choice, which is why
this lint is `Allow` by default.

`result.expect()` will let the thread panic on `Err`
values. Normally, you want to implement more sophisticated error handling,
and propagate errors upwards with `?` operator.

### Examples
```rust
option.expect("one");
result.expect("one");
```

Use instead:
```rust
option?;

// or

result?;
```

---

## `clippy::panic`

### What it does
Checks for usage of `panic!`.

### Why restrict this?
This macro, or panics in general, may be unwanted in production code.

### Example
```rust
panic!("even with a good reason");
```

---

## `clippy::let_underscore_must_use`

### What it does
Checks for `let _ = <expr>` where expr is `#[must_use]`

### Why restrict this?
To ensure that all `#[must_use]` types are used rather than ignored.

### Example
```rust
fn f() -> Result<u32, u32> {
    Ok(0)
}

let _ = f();
// is_ok() is marked #[must_use]
let _ = f().is_ok();
```

---

## `clippy::let_underscore_lock`

### What it does
Checks for `let _ = sync_lock`. This supports `mutex` and `rwlock` in
`parking_lot`. For `std` locks see the `rustc` lint
[`let_underscore_lock`](https://doc.rust-lang.org/nightly/rustc/lints/listing/deny-by-default.html#let-underscore-lock)

### Why is this bad?
This statement immediately drops the lock instead of
extending its lifetime to the end of the scope, which is often not intended.
To extend lock lifetime to the end of the scope, use an underscore-prefixed
name instead (i.e. _lock). If you want to explicitly drop the lock,
`std::mem::drop` conveys your intention better and is less error-prone.

### Example
```rust
let _ = mutex.lock();
```

Use instead:
```rust
let _lock = mutex.lock();
```

---

## `clippy::await_holding_lock`

### What it does
Checks for calls to `await` while holding a non-async-aware
`MutexGuard`.

### Why is this bad?
The Mutex types found in [`std::sync`](https://doc.rust-lang.org/stable/std/sync/) and
[`parking_lot`](https://docs.rs/parking_lot/latest/parking_lot/) are
not designed to operate in an async context across await points.

There are two potential solutions. One is to use an async-aware `Mutex`
type. Many asynchronous foundation crates provide such a `Mutex` type.
The other solution is to ensure the mutex is unlocked before calling
`await`, either by introducing a scope or an explicit call to
[`Drop::drop`](https://doc.rust-lang.org/std/ops/trait.Drop.html).

### Known problems
Will report false positive for explicitly dropped guards
([#6446](https://github.com/rust-lang/rust-clippy/issues/6446)). A
workaround for this is to wrap the `.lock()` call in a block instead of
explicitly dropping the guard.

### Example
```rust
async fn foo(x: &Mutex<u32>) {
  let mut guard = x.lock().unwrap();
  *guard += 1;
  baz().await;
}

async fn bar(x: &Mutex<u32>) {
  let mut guard = x.lock().unwrap();
  *guard += 1;
  drop(guard); // explicit drop
  baz().await;
}
```

Use instead:
```rust
async fn foo(x: &Mutex<u32>) {
  {
    let mut guard = x.lock().unwrap();
    *guard += 1;
  }
  baz().await;
}

async fn bar(x: &Mutex<u32>) {
  {
    let mut guard = x.lock().unwrap();
    *guard += 1;
  } // guard dropped here at end of scope
  baz().await;
}
```

---

## `clippy::await_holding_refcell_ref`

### What it does
Checks for calls to `await` while holding a `RefCell`, `Ref`, or `RefMut`.

### Why is this bad?
`RefCell` refs only check for exclusive mutable access
at runtime. Holding a `RefCell` ref across an await suspension point
risks panics from a mutable ref shared while other refs are outstanding.

### Known problems
Will report false positive for explicitly dropped refs
([#6353](https://github.com/rust-lang/rust-clippy/issues/6353)). A workaround for this is
to wrap the `.borrow[_mut]()` call in a block instead of explicitly dropping the ref.

### Example
```rust
async fn foo(x: &RefCell<u32>) {
  let mut y = x.borrow_mut();
  *y += 1;
  baz().await;
}

async fn bar(x: &RefCell<u32>) {
  let mut y = x.borrow_mut();
  *y += 1;
  drop(y); // explicit drop
  baz().await;
}
```

Use instead:
```rust
async fn foo(x: &RefCell<u32>) {
  {
     let mut y = x.borrow_mut();
     *y += 1;
  }
  baz().await;
}

async fn bar(x: &RefCell<u32>) {
  {
    let mut y = x.borrow_mut();
    *y += 1;
  } // y dropped here at end of scope
  baz().await;
}
```

---

## `clippy::redundant_clone`

### What it does
Checks for a redundant `clone()` (and its relatives) which clones an owned
value that is going to be dropped without further use.

### Why is this bad?
It is not always possible for the compiler to eliminate useless
allocations and deallocations generated by redundant `clone()`s.

### Known problems
False-negatives: analysis performed by this lint is conservative and limited.

### Example
```rust
{
    let x = Foo::new();
    call(x.clone());
    call(x.clone()); // this can just pass `x`
}

["lorem", "ipsum"].join(" ").to_string();

Path::new("/a/b").join("c").to_path_buf();
```

---

## `clippy::clone_on_ref_ptr`

### What it does
Checks for usage of `.clone()` on a ref-counted pointer,
(`Rc`, `Arc`, `rc::Weak`, or `sync::Weak`), and suggests calling Clone via unified
function syntax instead (e.g., `Rc::clone(foo)`).

### Why restrict this?
Calling `.clone()` on an `Rc`, `Arc`, or `Weak`
can obscure the fact that only the pointer is being cloned, not the underlying
data.

### Example
```rust
let x = Rc::new(1);

x.clone();
```

Use instead:
```rust
Rc::clone(&x);
```

---

## `clippy::needless_pass_by_value`

### What it does
Checks for functions taking arguments by value, but not
consuming them in its
body.

### Why is this bad?
Taking arguments by reference is more flexible and can
sometimes avoid
unnecessary allocations.

### Known problems
* This lint suggests taking an argument by reference,
however sometimes it is better to let users decide the argument type
(by using `Borrow` trait, for example), depending on how the function is used.

### Example
```rust
fn foo(v: Vec<i32>) {
    assert_eq!(v.len(), 42);
}
```
should be
```rust
fn foo(v: &[i32]) {
    assert_eq!(v.len(), 42);
}
```

---

## `clippy::ptr_arg`

### What it does
This lint checks for function arguments of type `&String`, `&Vec`,
`&PathBuf`, and `Cow<_>`. It will also suggest you replace `.clone()` calls
with the appropriate `.to_owned()`/`to_string()` calls.

### Why is this bad?
Requiring the argument to be of the specific type
makes the function less useful for no benefit; slices in the form of `&[T]`
or `&str` usually suffice and can be obtained from other types, too.

### Known problems
There may be `fn(&Vec)`-typed references pointing to your function.
If you have them, you will get a compiler error after applying this lint's
suggestions. You then have the choice to undo your changes or change the
type of the reference.

Note that if the function is part of your public interface, there may be
other crates referencing it, of which you may not be aware. Carefully
deprecate the function before applying the lint suggestions in this case.

### Example
```rust
fn foo(&Vec<u32>) { .. }
```

Use instead:
```rust
fn foo(&[u32]) { .. }
```

---

## `clippy::large_enum_variant`

### What it does
Checks for large size differences between variants on
`enum`s.

### Why is this bad?
Enum size is bounded by the largest variant. Having one
large variant can penalize the memory layout of that enum.

### Known problems
This lint obviously cannot take the distribution of
variants in your running program into account. It is possible that the
smaller variants make up less than 1% of all instances, in which case
the overhead is negligible and the boxing is counter-productive. Always
measure the change this lint suggests.

For types that implement `Copy`, the suggestion to `Box` a variant's
data would require removing the trait impl. The types can of course
still be `Clone`, but that is worse ergonomically. Depending on the
use case it may be possible to store the large data in an auxiliary
structure (e.g. Arena or ECS).

The lint will ignore the impact of generic types to the type layout by
assuming every type parameter is zero-sized. Depending on your use case,
this may lead to a false positive.

### Example
```rust
enum Test {
    A(i32),
    B([i32; 8000]),
}
```

Use instead:
```rust
// Possibly better
enum Test2 {
    A(i32),
    B(Box<[i32; 8000]>),
}
```

---

## `clippy::wildcard_enum_match_arm`

### What it does
Checks for wildcard enum matches using `_`.

### Why restrict this?
New enum variants added by library updates can be missed.

### Known problems
Suggested replacements may be incorrect if guards exhaustively cover some
variants, and also may not use correct path to enum if it's not present in the current scope.

### Example
```rust
match x {
    Foo::A(_) => {},
    _ => {},
}
```

Use instead:
```rust
match x {
    Foo::A(_) => {},
    Foo::B(_) => {},
}
```

---

## `clippy::fallible_impl_from`

### What it does
Checks for impls of `From<..>` that contain `panic!()` or `unwrap()`

### Why is this bad?
`TryFrom` should be used if there's a possibility of failure.

### Example
```rust
struct Foo(i32);

impl From<String> for Foo {
    fn from(s: String) -> Self {
        Foo(s.parse().unwrap())
    }
}
```

Use instead:
```rust
struct Foo(i32);

impl TryFrom<String> for Foo {
    type Error = ();
    fn try_from(s: String) -> Result<Self, Self::Error> {
        if let Ok(parsed) = s.parse() {
            Ok(Foo(parsed))
        } else {
            Err(())
        }
    }
}
```

---

## `clippy::rc_buffer`

### What it does
Checks for `Rc<T>` and `Arc<T>` when `T` is a mutable buffer type such as `String` or `Vec`.

### Why restrict this?
Expressions such as `Rc<String>` usually have no advantage over `Rc<str>`, since
it is larger and involves an extra level of indirection, and doesn't implement `Borrow<str>`.

While mutating a buffer type would still be possible with `Rc::get_mut()`, it only
works if there are no additional references yet, which usually defeats the purpose of
enclosing it in a shared ownership type. Instead, additionally wrapping the inner
type with an interior mutable container (such as `RefCell` or `Mutex`) would normally
be used.

### Known problems
This pattern can be desirable to avoid the overhead of a `RefCell` or `Mutex` for
cases where mutation only happens before there are any additional references.

### Example
```rust
fn foo(interned: Rc<String>) { ... }
```

Better:

```rust
fn foo(interned: Rc<str>) { ... }
```

---

## `clippy::undocumented_unsafe_blocks`

### What it does
Checks for `unsafe` blocks and impls without a `// SAFETY: ` comment
explaining why the unsafe operations performed inside
the block are safe.

Note the comment must appear on the line(s) preceding the unsafe block
with nothing appearing in between. The following is ok:
```rust
foo(
    // SAFETY:
    // This is a valid safety comment
    unsafe { *x }
)
```
But neither of these are:
```rust
// SAFETY:
// This is not a valid safety comment
foo(
    /* SAFETY: Neither is this */ unsafe { *x },
);
```

### Why restrict this?
Undocumented unsafe blocks and impls can make it difficult to read and maintain code.
Writing out the safety justification may help in discovering unsoundness or bugs.

### Example
```rust
use std::ptr::NonNull;
let a = &mut 42;

let ptr = unsafe { NonNull::new_unchecked(a) };
```
Use instead:
```rust
use std::ptr::NonNull;
let a = &mut 42;

// SAFETY: references are guaranteed to be non-null.
let ptr = unsafe { NonNull::new_unchecked(a) };
```

---

## `clippy::mem_forget`

### What it does
Checks for usage of `std::mem::forget(t)` where `t` is
`Drop` or has a field that implements `Drop`.

### Why restrict this?
`std::mem::forget(t)` prevents `t` from running its destructor, possibly causing leaks.
It is not possible to detect all means of creating leaks, but it may be desirable to
prohibit the simple ones.

### Example
```rust
mem::forget(Rc::new(55))
```

---

## `clippy::indexing_slicing`

### What it does
Checks for usage of indexing or slicing that may panic at runtime.

This lint does not report on indexing or slicing operations
that always panic, [out_of_bounds_indexing](#out_of_bounds_indexing) already
handles those cases.

### Why restrict this?
To avoid implicit panics from indexing and slicing.

There are “checked” alternatives which do not panic, and can be used with `unwrap()` to make
an explicit panic when it is desired.

### Limitations
This lint does not check for the usage of indexing or slicing on strings. These are covered
by the more specific `string_slice` lint.

### Example
```rust
// Vector
let x = vec![0, 1, 2, 3];

x[2];
x[100];
&x[2..100];

// Array
let y = [0, 1, 2, 3];

let i = 10; // Could be a runtime value
let j = 20;
&y[i..j];
```

Use instead:
```rust
x.get(2);
x.get(100);
x.get(2..100);

let i = 10;
let j = 20;
y.get(i..j);
```

---

## `clippy::manual_let_else`

### What it does

Warn of cases where `let...else` could be used

### Why is this bad?

`let...else` provides a standard construct for this pattern
that people can easily recognize. It's also more compact.

### Example

```rust
let v = if let Some(v) = w { v } else { return };
```

Could be written:

```rust
let Some(v) = w else { return };
```

---

## `clippy::iter_over_hash_type`

### What it does
This is a restriction lint which prevents the use of hash types (i.e., `HashSet` and `HashMap`) in for loops.

### Why restrict this?
Because hash types are unordered, when iterated through such as in a `for` loop, the values are returned in
an undefined order. As a result, on redundant systems this may cause inconsistencies and anomalies.
In addition, the unknown order of the elements may reduce readability or introduce other undesired
side effects.

### Example
```rust
    let my_map = std::collections::HashMap::<i32, String>::new();
    for (key, value) in my_map { /* ... */ }
```
Use instead:
```rust
    let my_map = std::collections::HashMap::<i32, String>::new();
    let mut keys = my_map.keys().clone().collect::<Vec<_>>();
    keys.sort();
    for key in keys {
        let value = &my_map[key];
    }
```
