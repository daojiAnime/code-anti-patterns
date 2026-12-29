<!-- COMPILED-REFERENCE: id=google-ts-style | kind=html_sections | origin=https://google.github.io/styleguide/tsguide.html | license=CC-BY-3.0 | sha256=9d7a4aa8e25851fc4e0c20ef8fa577c9d5ac1d6bbb2bf4f66e305ba1835636ba -->

# Google TypeScript Style Guide — Type System, Assertions, Exceptions & Disallowed Features

---

#### Type coercion

TypeScript code may use the `String()` and `Boolean()` (note: no `new`!) functions, string template literals, or `!!` to coerce types.

```ts
const bool = Boolean(0);
const str = String(aNumber);
const bool2 = !!str;
const str2 = `result: ${bool2}`;
```

Values of enum types (including unions of enum types and other types) must not be converted to booleans with `Boolean()` or `!!`, and must instead be compared explicitly with comparison operators.

```ts
enum SupportLevel {
  NONE,
  BASIC,
  ADVANCED,
}

const level: SupportLevel = ...;
let enabled = Boolean(level);

const maybeLevel: SupportLevel|undefined = ...;
enabled = !!maybeLevel;
```

```ts
enum SupportLevel {
  NONE,
  BASIC,
  ADVANCED,
}

const level: SupportLevel = ...;
let enabled = level !== SupportLevel.NONE;

const maybeLevel: SupportLevel|undefined = ...;
enabled = maybeLevel !== undefined && maybeLevel !== SupportLevel.NONE;
```

Why?

For most purposes, it doesn’t matter what number or string value an enum name is mapped to at runtime, because values of enum types are referred to by name in source code. Consequently, engineers are accustomed to not thinking about this, and so situations where it does matter are undesirable because they will be surprising. Such is the case with conversion of enums to booleans; in particular, by default, the first declared enum value is falsy (because it is 0) while the others are truthy, which is likely to be unexpected. Readers of code that uses an enum value may not even know whether it’s the first declared value or not.

Using string concatenation to cast to string is discouraged, as we check that operands to the plus operator are of matching types.

#### Coercing to numbers

Number parsing can fail in a wide variety of ways, with many surprising corner cases, and the different methods to parse numbers each have different and sometimes inconsistent behavior (e.g. whitespace, empty strings, scientific notation, overflow to infinity, radix prefixes, etc). Further, parsing at the wrong layer can often be a code smell. Code must check the output of any numeric coercion and explicitly handle any possible non-throwing failure cases (e.g. handling any `NaN` results).

Code must not use unary plus (e.g. `+str`) or `parseFloat` to coerce strings to numbers. The former is too easy to miss in a code review, and the latter silently ignores trailing garbage in the input string. In both cases, prefer `Number` instead.

Code must not use `parseInt` unless a non-decimal radix is required. In this case, the input string must be checked for validity (i.e. all characters are valid digits) before parsing to ensure trailing garbage is not silently ignored. The output must also be checked against `NaN`.

```ts
const x = +y;
const x1 = parseFloat(y1);
```

```ts
const x = Number(y);
if (!isFinite(x)) throw new Error(...);
```

#### Implicit coercion

Do not use explicit boolean coercions in conditional clauses that have implicit boolean coercion (specifically, the conditions in `if`, `for`, and `while` statements).

```ts
const foo: MyInterface|null = ...;
if (!!foo) {...}
while (!!foo) {...}
```

```ts
const foo: MyInterface|null = ...;
if (foo) {...}
while (foo) {...}
```

As with explicit conversions, values of enum types (including unions of enum types and other types) must not be implicitly coerced to booleans, and must instead be compared explicitly with comparison operators.

```ts
enum SupportLevel {
  NONE,
  BASIC,
  ADVANCED,
}

const level: SupportLevel = ...;
if (level) {...}

const maybeLevel: SupportLevel|undefined = ...;
if (maybeLevel) {...}
```

```ts
enum SupportLevel {
  NONE,
  BASIC,
  ADVANCED,
}

const level: SupportLevel = ...;
if (level !== SupportLevel.NONE) {...}

const maybeLevel: SupportLevel|undefined = ...;
if (maybeLevel !== undefined && maybeLevel !== SupportLevel.NONE) {...}
```

Other types of values may be either implicitly coerced to booleans or compared explicitly with comparison operators:

```ts
// Explicitly comparing > 0 is OK:
if (arr.length > 0) {...}
// so is relying on boolean coercion:
if (arr.length) {...}
```

---

#### Exception handling

Exceptions are an important part of the language and should be used whenever exceptional cases occur.

Custom exceptions provide a great way to convey additional error information from functions. They should be defined and used wherever the native `Error` type is insufficient.

Prefer throwing exceptions over ad-hoc error-handling approaches (such as passing an error container reference type, or returning an object with an error property).

#### Instantiate errors using new

``

Always use `new Error()` when instantiating exceptions, instead of just calling `Error()`. Both forms create a new `Error` instance, but using `new` is more consistent with how other objects are instantiated.

```ts
throw new Error('Foo is not a valid bar.');
```

```ts
throw Error('Foo is not a valid bar.');
```

#### Only throw errors

Although JavaScript allows throwing arbitrary values, stack traces are only populated if the thrown value is an `Error`. Do not throw primitives (including strings, numbers, null or undefined) or objects that are not instances of `Error` or a subclass. This restriction also extends to all APIs that may throw their arguments, including `Promise.reject` or `AbortSignal`’s various `abort` methods.

```ts
// bad: does not get a stack trace.
throw 'oh noes!';
// For promises
new Promise((resolve, reject) => void reject('oh noes!'));
Promise.reject();
Promise.reject('oh noes!');
// For abort signals
new AbortController().abort('my custom abort error');
AbortSignal.abort('my other custom abort error');
```

Instead, only throw (subclasses of) `Error`:

```ts
// Throw only Errors
throw new Error('oh noes!');
// ... or subtypes of Error.
class MyError extends Error {}
throw new MyError('my oh noes!');
// For promises
new Promise((resolve) => resolve()); // No reject is OK.
new Promise((resolve, reject) => void reject(new Error('oh noes!')));
Promise.reject(new Error('oh noes!'));
// For abort signals
new AbortController().abort();  // No reason is OK.
AbortSignal.abort();
new AbortController().abort(new Error('my custom abort error'));
AbortSignal.abort(new Error('my other custom abort error'));
```

Note: Calling `AbortController#abort` or `AbortSignal.abort` with no arguments is valid because a new “AbortError” `DOMException` will be created by default and assigned as the `AbortSignal#reason` (see MDN).

#### Catching and rethrowing

When catching errors, code should assume that all thrown errors are instances of `Error`.

```ts
function assertIsError(e: unknown): asserts e is Error {
  if (!(e instanceof Error)) throw new Error("e is not an Error");
}

try {
  doSomething();
} catch (e: unknown) {
  // All thrown errors must be Error subtypes. Do not handle
  // other possible values unless you know they are thrown.
  assertIsError(e);
  displayError(e.message);
  // or rethrow:
  throw e;
}
```

Exception handlers must not defensively handle non-`Error` types unless the called API is conclusively known to throw non-`Error`s in violation of the above rule. In that case, a comment should be included to specifically identify where the non-`Error`s originate.

```ts
try {
  badApiThrowingStrings();
} catch (e: unknown) {
  // Note: bad API throws strings instead of errors.
  if (typeof e === 'string') { ... }
}
```

Why?

Avoid overly defensive programming. Repeating the same defenses against a problem that will not exist in most code leads to boiler-plate code that is not useful.

#### Empty catch blocks

It is very rarely correct to do nothing in response to a caught exception. When it truly is appropriate to take no action whatsoever in a catch block, the reason this is justified is explained in a comment.

```ts
  try {
    return handleNumericResponse(response);
  } catch (e: unknown) {
    // Response is not numeric. Continue to handle as text.
  }
  return handleTextResponse(response);
```

Disallowed:

```ts
  try {
    shouldFail();
    fail('expected an error');
  } catch (expected: unknown) {
  }
```

Tip: Unlike in some other languages, patterns like the above simply don’t work since this will catch the error thrown by `fail`. Use `assertThrows()` instead.

#### ErrorOptions cause must be an Error object

When passing an argument for the ErrorOptions parameter, the `cause` property must be initialized with a subtype of error. This effectively creates a chain of error objects with useful stack traces.

```ts
try {
  ...
} catch (e: unknown) {
  if (e instanceof Error) {
    throw new Error('Something went wrong', {cause: e});
  }
}
```

```ts
const status = doSomething();
if (status !== success) {
  throw new Error('doSomething failed', {cause: status});
}
```

If the `cause` initializer refers to the catch clause variable of type unknown, it’s ok to omit a type check, since our codebase assumes you cannot throw anything other than an `Error` object.

```ts
try {
  ...
} catch (e: unknown) {
  // No need to check the type of e.
  throw new Error('Something went wrong', {cause: e});
}
```

In TypeScript, type `Error` happens to be assignable to `ErrorOptions`. Thus it is possible to pass an error object accidentally as the ErrorOptions parameter, which is very likely a bug in the code.

```ts
try {
  ...
} catch (e: unknown) {
  if (e instanceof Error) {
    throw new Error('Something went wrong', e);
  }
}
```

---

#### Type and non-nullability assertions

Type assertions (`x as SomeType`) and non-nullability assertions (`y!`) are unsafe. Both only silence the TypeScript compiler, but do not insert any runtime checks to match these assertions, so they can cause your program to crash at runtime.

Because of this, you should not use type and non-nullability assertions without an obvious or explicit reason for doing so.

Instead of the following:

```ts
(x as Foo).foo();

y!.bar();
```

When you want to assert a type or non-nullability the best answer is to explicitly write a runtime check that performs that check.

```ts
// assuming Foo is a class.
if (x instanceof Foo) {
  x.foo();
}

if (y) {
  y.bar();
}
```

Sometimes due to some local property of your code you can be sure that the assertion form is safe. In those situations, you should add clarification to explain why you are ok with the unsafe behavior:

```ts
// x is a Foo, because ...
(x as Foo).foo();

// y cannot be null, because ...
y!.bar();
```

If the reasoning behind a type or non-nullability assertion is obvious, the comments may not be necessary. For example, generated proto code is always nullable, but perhaps it is well-known in the context of the code that certain fields are always provided by the backend. Use your judgement.

#### Type assertion syntax

Type assertions must use the `as` syntax (as opposed to the angle brackets syntax). This enforces parentheses around the assertion when accessing a member.

```ts
const x = (<Foo>z).length;
const y = <Foo>z.length;
```

```ts
// z must be Foo because ...
const x = (z as Foo).length;
```

#### Double assertions

From the TypeScript handbook, TypeScript only allows type assertions which convert to a more specific or less specific version of a type. Adding a type assertion (`x as Foo`) which does not meet this criteria will give the error: “Conversion of type ‘X’ to type ‘Y’ may be a mistake because neither type sufficiently overlaps with the other.”

If you are sure an assertion is safe, you can perform a double assertion. This involves casting through `unknown` since it is less specific than all types.

```ts
// x is a Foo here, because...
(x as unknown as Foo).fooMethod();
```

Use `unknown` (instead of `any` or `{}`) as the intermediate type.

#### Type assertions and object literals

Use type annotations (`: Foo`) instead of type assertions (`as Foo`) to specify the type of an object literal. This allows detecting refactoring bugs when the fields of an interface change over time.

```ts
interface Foo {
  bar: number;
  baz?: string;  // was "bam", but later renamed to "baz".
}

const foo = {
  bar: 123,
  bam: 'abc',  // no error!
} as Foo;

function func() {
  return {
    bar: 123,
    bam: 'abc',  // no error!
  } as Foo;
}
```

```ts
interface Foo {
  bar: number;
  baz?: string;
}

const foo: Foo = {
  bar: 123,
  bam: 'abc',  // complains about "bam" not being defined on Foo.
};

function func(): Foo {
  return {
    bar: 123,
    bam: 'abc',   // complains about "bam" not being defined on Foo.
  };
}
```

---

### Disallowed features

#### Wrapper objects for primitive types

TypeScript code must not instantiate the wrapper classes for the primitive types `String`, `Boolean`, and `Number`. Wrapper classes have surprising behavior, such as `new Boolean(false)` evaluating to `true`.

```ts
const s = new String('hello');
const b = new Boolean(false);
const n = new Number(5);
```

The wrappers may be called as functions for coercing (which is preferred over using `+` or concatenating the empty string) or creating symbols. See type coercion for more information.

#### Automatic Semicolon Insertion

Do not rely on Automatic Semicolon Insertion (ASI). Explicitly end all statements using a semicolon. This prevents bugs due to incorrect semicolon insertions.

#### Const enums

Code must not use `const enum`; use plain `enum` instead.

Why?

TypeScript enums already cannot be mutated; `const enum` is a separate language feature related to optimization that makes the enum invisible to JavaScript users of the module.

#### Debugger statements

Debugger statements must not be included in production code.

```ts
function debugMe() {
  debugger;
}
```

#### with

``

Do not use the `with` keyword. It makes your code harder to understand and has been banned in strict mode since ES5.

#### Dynamic code evaluation

Do not use `eval` or the `Function(...string)` constructor (except for code loaders). These features are potentially dangerous and simply do not work in environments using strict Content Security Policies.

#### Non-standard features

Do not use non-standard ECMAScript or Web Platform features.

This includes:
- Old features that have been marked deprecated or removed entirely from ECMAScript / the Web Platform (see MDN)
- New ECMAScript features that are not yet standardized
- Avoid using features that are in current TC39 working draft or currently in the proposal process
- Use only ECMAScript features defined in the current ECMA-262 specification
- Proposed but not-yet-complete web standards:
- WHATWG proposals that have not completed the proposal process.
- Non-standard language “extensions” (such as those provided by some external transpilers)

Projects targeting specific JavaScript runtimes, such as latest-Chrome-only, Chrome extensions, Node.JS, Electron, can obviously use those APIs. Use caution when considering an API surface that is proprietary and only implemented in some browsers; consider whether there is a common library that can abstract this API surface away for you.

#### Modifying built-in objects

Never modify built-in types, either by adding methods to their constructors or to their prototypes. Avoid depending on libraries that do this.

Do not add symbols to the global object unless absolutely necessary (e.g. required by a third-party API).

---

### Undefined and null

TypeScript supports `undefined` and `null` types. Nullable types can be constructed as a union type (`string|null`); similarly with `undefined`. There is no special syntax for unions of `undefined` and `null`.

TypeScript code can use either `undefined` or `null` to denote absence of a value, there is no general guidance to prefer one over the other. Many JavaScript APIs use `undefined` (e.g. `Map.get`), while many DOM and Google APIs use `null` (e.g. `Element.getAttribute`), so the appropriate absent value depends on the context.

#### Nullable/undefined type aliases

Type aliases must not include `|null` or `|undefined` in a union type. Nullable aliases typically indicate that null values are being passed around through too many layers of an application, and this clouds the source of the original issue that resulted in `null`. They also make it unclear when specific values on a class or interface might be absent.

Instead, code must only add `|null` or `|undefined` when the alias is actually used. Code should deal with null values close to where they arise, using the below techniques.

```ts
// Bad
type CoffeeResponse = Latte|Americano|undefined;

class CoffeeService {
  getLatte(): CoffeeResponse { ... };
}
```

```ts
// Better
type CoffeeResponse = Latte|Americano;

class CoffeeService {
  getLatte(): CoffeeResponse|undefined { ... };
}
```

---

### any Type

``

TypeScript’s `any` type is a super and subtype of all other types, and allows dereferencing all properties. As such, `any` is dangerous - it can mask severe programming errors, and its use undermines the value of having static types in the first place.

Consider not to use `any`. In circumstances where you want to use `any`, consider one of:
- Provide a more specific type
- Use `unknown`
- Suppress the lint warning and document why

#### Providing a more specific type

Use interfaces , an inline object type, or a type alias:

```ts
// Use declared interfaces to represent server-side JSON.
declare interface MyUserJson {
  name: string;
  email: string;
}

// Use type aliases for types that are repetitive to write.
type MyType = number|string;

// Or use inline object types for complex returns.
function getTwoThings(): {something: number, other: string} {
  // ...
  return {something, other};
}

// Use a generic type, where otherwise a library would say `any` to represent
// they don't care what type the user is operating on (but note "Return type
// only generics" below).
function nicestElement<T>(items: T[]): T {
  // Find the nicest element in items.
  // Code can also put constraints on T, e.g. <T extends HTMLElement>.
}
```

#### Using unknown over any

````

The `any` type allows assignment into any other type and dereferencing any property off it. Often this behaviour is not necessary or desirable, and code just needs to express that a type is unknown. Use the built-in type `unknown` in that situation — it expresses the concept and is much safer as it does not allow dereferencing arbitrary properties.

```ts
// Can assign any value (including null or undefined) into this but cannot
// use it without narrowing the type or casting.
const val: unknown = value;
```

```ts
const danger: any = value /* result of an arbitrary expression */;
danger.whoops();  // This access is completely unchecked!
```

To safely use `unknown` values, narrow the type using a type guard

#### Suppressing any lint warnings

``

Sometimes using `any` is legitimate, for example in tests to construct a mock object. In such cases, add a comment that suppresses the lint warning, and document why it is legitimate.

```ts
// This test only needs a partial implementation of BookService, and if
// we overlooked something the test will fail in an obvious way.
// This is an intentionally unsafe partial mock
// tslint:disable-next-line:no-any
const mockBookService = ({get() { return mockBook; }} as any) as BookService;
// Shopping cart is not used in this test
// tslint:disable-next-line:no-any
const component = new MyComponent(mockBookService, /* unused ShoppingCart */ null as any);
```

---

### {} Type

``

The `{}` type, also known as an empty interface type, represents an interface with no properties. An empty interface type has no specified properties and therefore any non-nullish value is assignable to it.

```ts
let player: {};

player = {
  health: 50,
}; // Allowed.

console.log(player.health) // Property 'health' does not exist on type '{}'.
```

```ts
function takeAnything(obj:{}) {

}

takeAnything({});
takeAnything({ a: 1, b: 2 });
```

Google3 code should not use `{}` for most use cases. `{}` represents any non-nullish primitive or object type, which is rarely appropriate. Prefer one of the following more-descriptive types:
- `unknown` can hold any value, including `null` or `undefined`, and is generally more appropriate for opaque values.
- `Record<string, T>` is better for dictionary-like objects, and provides better type safety by being explicit about the type `T` of contained values (which may itself be `unknown`).
- `object` excludes primitives as well, leaving only non-nullish functions and objects, but without any other assumptions about what properties may be available.

---

### Wrapper types

There are a few types related to JavaScript primitives that should not ever be used:
- `String`, `Boolean`, and `Number` have slightly different meaning from the corresponding primitive types `string`, `boolean`, and `number`. Always use the lowercase version.
- `Object` has similarities to both `{}` and `object`, but is slightly looser. Use `{}` for a type that include everything except `null` and `undefined`, or lowercase `object` to further exclude the other primitive types (the three mentioned above, plus `symbol` and `bigint`).

Further, never invoke the wrapper types as constructors (with `new`).

---

#### @ts-ignore

Do not use `@ts-ignore` nor the variants `@ts-expect-error` or `@ts-nocheck`.

Why?

They superficially seem to be an easy way to “fix” a compiler error, but in practice, a specific compiler error is often caused by a larger problem that can be fixed more directly.

For example, if you are using `@ts-ignore` to suppress a type error, then it’s hard to predict what types the surrounding code will end up seeing. For many type errors, the advice in how to best use `any` is useful.

You may use `@ts-expect-error` in unit tests, though you generally should not. `@ts-expect-error` suppresses all errors. It’s easy to accidentally over-match and suppress more serious errors. Consider one of:
- When testing APIs that need to deal with unchecked values at runtime, add casts to the expected type or to `any` and add an explanatory comment. This limits error suppression to a single expression.
- Suppress the lint warning and document why, similar to suppressing `any` lint warnings.
