<!-- COMPILED-REFERENCE: id=eslint-react-rules | kind=llms_txt_rules | origin=https://eslint-react.xyz/llms-full.txt | license=MIT | sha256=5423aee1e2cc691a45417a4aebfce9c702140bb1aeb00a3cad2a5465def40ce4 -->

# @eslint-react Modern TypeScript/React 19 Anti-Pattern Rules

---

## `@eslint-react/no-nested-component-definitions`

### Rule Details

Component definitions inside other components cause them to be recreated on every render, which can lead to performance issues and unexpected behavior.

When a component is defined inside another component:

- It gets recreated on every render of the parent component
- It loses its internal state when the parent re-renders
- It defeats prop memoization and optimization techniques
- It creates new function references on every render

React is responsible for rendering components when necessary to optimize the user experience. It is declarative: you tell React what to render in your component's logic, and React will figure out how best to display it to your user. Components should only be used in JSX. Don't call them as regular functions — React should call them.

Instead, define every component at the top level.

### Examples

### Nesting a child component definition inside another component

```tsx
// 🔴 Problem: Profile is recreated on every render of Gallery, causing child component state loss and preventing memo optimization
function Gallery() {
  // 🔴 Never define a component inside another component!
  function Profile() {
    /* ... */
  }
  // ...
}
```

### Defining components at the top level of the module and passing data via props

```tsx
// 🟢 Recommended: Define all components at the top level; pass data via props when needed
// 🟢 Declare components at the top level
function Gallery() {
  // ...
}
function Profile() {
  /* ... */
}
```

When a child component needs data from a parent, [pass it by props](https://react.dev/learn/passing-props-to-a-component) instead of nesting definitions.

### Calling components as regular functions

Components should only be used in JSX. Don't call them as regular functions. React must decide when your component function is called during rendering. In React, you do this using JSX.

```tsx
// 🔴 Problem: calling a component as a regular function
function BlogPost() {
  return <Layout>{Article()}</Layout>;
  //                        ^^^ Never call component functions directly.
}
```

```tsx
// 🟢 Recommended: use components in JSX
function BlogPost() {
  return (
    <Layout>
      <Article />
    </Layout>
  );
}
```

If a component contains Hooks, calling it directly can easily violate the Rules of Hooks when called in a loop or conditionally. Letting React orchestrate rendering also allows components to participate in reconciliation, enables local state through Hooks, and allows React to skip over components that don't need re-rendering.

---

## `@eslint-react/no-nested-lazy-component-declarations`

### Rule Details

Lazy component declarations inside other components cause them to be recreated on every render, which can lead to performance issues and unexpected behavior.

When a lazy component is declared inside another component:

- It gets recreated on every render of the parent component
- It loses its internal state when the parent re-renders
- It defeats props memoization and optimization techniques
- It creates new function references on every render

Just like regular components, lazy components should be declared at the top level of your module so that React can properly track their identity across renders. When a lazy component is recreated, React treats it as a different component type, causing the old one to unmount and the new one to mount — discarding all state and DOM nodes in the process.

### Examples

### Declaring lazy components inside a component

```tsx
// 🔴 Problem: Declaring MarkdownPreview inside Editor causes the lazy component to be recreated on every render, resetting its state unexpectedly
import { lazy } from "react";

function Editor() {
  const MarkdownPreview = lazy(() => import("./MarkdownPreview.js"));
  //    ^^^ Do not declare lazy components that wrap dynamic imports inside other components or hooks. Instead, always declare them at the top level of your module.
  // ...
}
```

### Declaring lazy components at the module level

```tsx
// 🟢 Recommended: Declare lazy components at the module level to keep references stable and state persistent
import { lazy } from "react";

const MarkdownPreview = lazy(() => import("./MarkdownPreview.js"));

function Editor() {
  // ...
}
```

---

## `@eslint-react/no-leaked-conditional-rendering`

### Rule Details

Using the `&&` operator to render an element conditionally in JSX can cause unexpected values to be rendered or even crash the rendering.

### Examples

### Using a number directly as a condition

```tsx
// 🔴 Problem: When count is 0, 0 will be rendered directly on the page
interface MyComponentProps {
  count: number;
}

function MyComponent({ count }: MyComponentProps) {
  return <div>{count && <span>There are {count} results</span>}</div>;
  //           ^^^ Potential leaked value 'count' that might cause unintentionally rendered values or rendering crashes.
}
```

```tsx
// 🟢 Recommended: Use a comparison expression or ternary operator to ensure only boolean evaluation results are rendered
interface MyComponentProps {
  count: number;
}

function MyComponent({ count }: MyComponentProps) {
  return <div>{count > 0 && <span>There are {count} results</span>}</div>;
}
```

### Using array length as a condition

```tsx
// 🔴 Problem: When items.length is 0, 0 may leak into the DOM
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>{items.length && <List items={items} />}</div>;
  //           ^^^ Potential leaked value 'items.length' that might cause unintentionally rendered values or rendering crashes.
}
```

```tsx
// 🟢 Recommended: Use !!, Boolean(), or a comparison expression to avoid leaking
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>{!!items.length && <List items={items} />}</div>;
}
```

```tsx
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>{Boolean(items.length) && <List items={items} />}</div>;
}
```

```tsx
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>{items.length > 0 && <List items={items} />}</div>;
}
```

```tsx
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>{items.length ? <List items={items} /> : null}</div>;
}
```

```tsx
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>{items.length ? <List items={items} /> : <EmptyList />}</div>;
}
```

### Using an array element as a condition

```tsx
// 🔴 Problem: When items\[0] is an empty string or 0, that value may be rendered unexpectedly
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>{items[0] && <List items={items} />}</div>;
  //           ^^^ Potential leaked value 'items[0]' that might cause unintentionally rendered values or rendering crashes.
}
```

### Using a logical OR expression as a condition

```tsx
// 🔴 Problem: (numberA || numberB) may return 0 or another falsy value and leak onto the page
interface MyComponentProps {
  numberA: number;
  numberB: number;
}

function MyComponent({ numberA, numberB }: MyComponentProps) {
  return (
    <div>{(numberA || numberB) && <Results>{numberA + numberB}</Results>}</div>
    //    ^^^ Potential leaked value '(numberA || numberB)' that might cause unintentionally rendered values or rendering crashes.
  );
}
```

### Using negation for conditional rendering

```tsx
// 🔵 OK: When the condition expression explicitly produces a boolean result, no value will leak
interface MyComponentProps {
  items: string[];
  count: number;
}

function MyComponent({ items, count }: MyComponentProps) {
  return <div>{!count && "No results found"}</div>;
}
```

### Rendering arrays or strings directly

```tsx
// 🔵 OK: Directly rendering values known to be React nodes does not require conditional checks
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>{items}</div>;
}
```

```tsx
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items }: MyComponentProps) {
  return <div>There are {items.length} items</div>;
}
```

### Using a default value fallback

```tsx
// 🔵 OK: Using `||` to provide a fallback value is a common default-value pattern, not conditional rendering
interface MyComponentProps {
  customTitle: string;
}

const defaultTitle = "Default Title";

function MyComponent({ customTitle }: MyComponentProps) {
  return <div>{customTitle || defaultTitle}</div>;
}
```

---

## `@eslint-react/no-array-index-key`

### Rule Details

The order of items in list rendering can change over time if an item is inserted, deleted, or the array is reordered. Using indexes as keys often leads to subtle, confusing errors.

Note that the harm is limited for a truly static list that is never reordered, filtered, or appended to — React's default behavior when no `key` is specified is to use the index, and the [official React documentation](https://react.dev/learn/rendering-lists#why-does-react-need-keys) frames this pitfall around lists that may change order or gain/lose items. This rule stays strict by default; if you intentionally render such static lists, you can disable it selectively for those cases.

### Examples

### Rendering a list with stable identities

When your data items have a unique identifier, use it as the `key` so React can correctly track each element across reorders, insertions, and deletions.

```tsx
// 🔴 Problem: Using the array index as a key causes state issues when sorting, adding, or removing items
interface MyComponentProps {
  items: { id: string; name: string }[];
}

function MyComponent({ items }: MyComponentProps) {
  return (
    <ul>
      {items.map((item, index) => (
        //              ^^^ Do not use an item's index in the array as its key.
        <li key={index}>{item.name}</li>
      ))}
    </ul>
  );
}
```

```tsx
// 🟢 Recommended: Use the data's own unique identifier as the key
interface MyComponentProps {
  items: { id: string; name: string }[];
}

function MyComponent({ items }: MyComponentProps) {
  return (
    <ul>
      {items.map((item) => <li key={item.id}>{item.name}</li>)}
    </ul>
  );
}
```

### Deriving the key from the index

Wrapping the index in a string or a conversion does not make it a stable identity — the key still changes whenever the list is reordered. The rule also reports indexes used in template literals, string concatenation, and `String()`, `Number()`, or `.toString()` conversions.

```tsx
// 🔴 Problem: The key is still derived from the array index
interface MyComponentProps {
  items: { id: string; name: string }[];
}

function MyComponent({ items }: MyComponentProps) {
  return (
    <ul>
      {items.map((item, index) => (
        //              ^^^ Do not use an item's index in the array as its key.
        <li key={`item-${index}`}>{item.name}</li>
      ))}
      {items.map((item, index) => (
        //              ^^^ Do not use an item's index in the array as its key.
        <li key={String(index)}>{item.name}</li>
      ))}
    </ul>
  );
}
```

```tsx
// 🟢 Recommended: Derive the key from the data itself
interface MyComponentProps {
  items: { id: string; name: string }[];
}

function MyComponent({ items }: MyComponentProps) {
  return (
    <ul>
      {items.map((item) => <li key={`item-${item.id}`}>{item.name}</li>)}
    </ul>
  );
}
```

### Falling back to the index

Using the index as a fallback when an identifier is missing still gives some items an unstable identity. The rule checks every branch a key may evaluate to, including `??`, `||`, and ternary expressions.

```tsx
// 🔴 Problem: Items without an id silently fall back to the index
interface MyComponentProps {
  items: { id?: string; name: string }[];
}

function MyComponent({ items }: MyComponentProps) {
  return (
    <ul>
      {items.map((item, index) => (
        //              ^^^ Do not use an item's index in the array as its key.
        <li key={item.id ?? index}>{item.name}</li>
      ))}
    </ul>
  );
}
```

```tsx
// 🟢 Recommended: Assign a stable id when the item is created, not at render time
interface MyComponentProps {
  items: { id: string; name: string }[];
}

function createItem(name: string) {
  return { id: crypto.randomUUID(), name };
}

function MyComponent({ items }: MyComponentProps) {
  return (
    <ul>
      {items.map((item) => <li key={item.id}>{item.name}</li>)}
    </ul>
  );
}
```

### Rendering nested lists

When rendering nested lists, both the outer and inner items need stable keys. Using the item's own identifier ensures React can correctly track elements at every level.

```tsx
// 🟢 Recommended: Use stable identifiers for both outer and inner list items
interface Recipe {
  id: string;
  name: string;
  ingredients: string[];
}

function RecipeList({ recipes }: { recipes: Recipe[] }) {
  return (
    <div>
      <h1>Recipes</h1>
      {recipes.map((recipe) => (
        <div key={recipe.id}>
          <h2>{recipe.name}</h2>
          <ul>
            {recipe.ingredients.map((ingredient) => (
              <li key={ingredient}>{ingredient}</li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
```

### Rendering multiple elements per list item

When each list item needs to render multiple elements, use `Fragment` with a stable key so React can track the group without adding extra DOM nodes.

```tsx
// 🟢 Recommended: Use Fragment with a stable key for multi-element items
import { Fragment } from "react";

interface Person {
  id: string;
  name: string;
  bio: string;
}

function List({ people }: { people: Person[] }) {
  const listItems = people.map((person) => (
    <Fragment key={person.id}>
      <h1>{person.name}</h1>
      <p>{person.bio}</p>
    </Fragment>
  ));
  return <ul>{listItems}</ul>;
}
```

---

## `@eslint-react/no-unstable-default-props`

### Rule Details

When using object destructuring syntax, you can set the default value for a given property if it does not exist. If you set the default value to one of the values that is compared by identity, then each time the destructuring is evaluated the JS engine will create a new, distinct value in the destructured variable.

This harms performance, as it means that React will have to re-evaluate hooks and re-render memoized components more often than necessary.

To fix the violations, the easiest way is to use a referencing variable in module scope instead of using the literal values.

### Examples

### Using array literals as default props

Array literals `[]` create a new reference every time, causing Hooks or memoized components that depend on the reference to recompute frequently.

```tsx
// 🔴 Problem: Array literal as a default prop creates a new reference on every render
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items = [] }: MyComponentProps) {
  //                           ^^^ An 'Array literal' as a default prop. This could lead to a potential infinite render loop in React. Use a variable instead of 'Array literal'.
  return null;
}
```

```tsx
// 🟢 Recommended: Use a stable module-level variable instead of a literal
import React from "react";

const emptyArray: string[] = [];

interface MyComponentProps {
  items: string[];
}

function MyComponent({ items = emptyArray }: MyComponentProps) {
  return null;
}
```

### Using object literals as default props

Object literals `{}` also create a new reference on every render, causing unnecessary re-render overhead.

```tsx
// 🔴 Problem: Object literal as a default prop
interface MyComponentProps {
  items: Record<string, string>;
}

function MyComponent({ items = {} }: MyComponentProps) {
  //                           ^^^ An 'Object literal' as a default prop. This could lead to a potential infinite render loop in React. Use a variable instead of 'Object literal'.
  return null;
}
```

```tsx
// 🟢 Recommended: Use a stable module-level object variable
import React from "react";

const emptyObject = {};

interface MyComponentProps {
  items: Record<string, string>;
}

function MyComponent({ items = emptyObject }: MyComponentProps) {
  return null;
}
```

### Using arrow functions as default props

Arrow function expressions generate a new function reference on every render, breaking memo optimizations for child components.

```tsx
// 🔴 Problem: Arrow function as a default prop
interface MyComponentProps {
  onClick: () => void;
}

function MyComponent({ onClick = () => {} }: MyComponentProps) {
  //                             ^^^ An 'arrow function expression' as a default prop. This could lead to a potential infinite render loop in React. Use a variable instead of 'arrow function expression'.
  return null;
}
```

```tsx
// 🟢 Recommended: Use a stable module-level function reference
import React from "react";

const noop = () => {};

interface MyComponentProps {
  onClick: () => void;
}

function MyComponent({ onClick = noop }: MyComponentProps) {
  return null;
}
```

### Using unstable default values in destructured props

Even when assigning default values after destructuring `props`, using literals still causes the same reference instability problem.

```tsx
// 🔴 Problem: Using an array literal after destructuring
interface MyComponentProps {
  items: string[];
}

function MyComponent(props: MyComponentProps) {
  const { items = [] } = props;
  //              ^^^ An 'Array literal' as a default prop. This could lead to a potential infinite render loop in React. Use a variable instead of 'Array literal'.
  return null;
}
```

```tsx
// 🟢 Recommended: Use a stable module-level variable
import React from "react";

const emptyArray: string[] = [];

interface MyComponentProps {
  items: string[];
}

function MyComponent(props: MyComponentProps) {
  const { items = emptyArray } = props;

  return null;
}
```

### Using the React Compiler

With the React Compiler, components are automatically compiled and optimized for reference stability in the default `infer` compilation mode, so literal default values are acceptable. The `"use memo"` directive explicitly opts a component into compilation when using the `annotation` compilation mode.

```tsx
// 🔵 OK: The React Compiler automatically optimizes references
interface MyComponentProps {
  items: string[];
}

function MyComponent({ items = [] }: MyComponentProps) {
  "use memo";
  return null;
}
```

### Using primitive types as default props

Primitive types (number, string, boolean, etc.) are compared by value and don't have reference instability issues, so they can be inlined directly.

```tsx
// 🔵 OK: Primitive default props are safe
interface MyComponentProps {
  num: number;
  str: string;
  bool: boolean;
}

function MyComponent({ num = 3, str = "foo", bool = true }: MyComponentProps) {
  //                   ^^^ Primitives are all compared by value, so they are safe to inline as default props.
  return null;
}
```

---

## `@eslint-react/no-unstable-context-value`

### Rule Details

React will re-render all consumers of a context whenever the context value changes, and if the value is not stable this can lead to unnecessary re-renders.

<Callout type="warn">
Since React 19 allows `<Context>` to be used as a provider directly, this rule treats any component whose name ends with `Context` (or `CONTEXT`) as a context provider. A context that doesn't follow this naming convention (e.g. `const theme = createContext("")`) will be missed. Enable [`react-naming-convention/context-name`](./naming-convention-context-name) alongside this rule to enforce the naming convention this detection depends on.
</Callout>

### Examples

### Creating a new object as the Context value on every render

JavaScript objects and functions get a new reference every time they are recreated. If you pass an object literal directly in JSX, the Provider will think the value has changed on every render, causing all consumers to re-render unnecessarily.

```tsx
// 🔴 Problem: Object literals create a new reference on every render
import React from "react";

const MyContext = React.createContext({});

function MyComponentProvider() {
  return (
    <MyContext.Provider value={{ foo: "bar" }}>
      {/*                      ^^^^^^^^^^^^^^ */}
      {/*                      - An 'Object literal' passed as the value prop to the context provider should not be constructed. It will change on every render. Consider wrapping it in a useMemo hook. */}
      <ExampleConsumer />
    </MyContext.Provider>
  );
}
```

```tsx
// 🟢 Recommended: Lift the value to module scope or use useMemo to keep the reference stable
import React, { useMemo } from "react";

const MyContext = React.createContext({});

const value = { foo: "bar" };

function MyComponentProvider() {
  return (
    <MyContext.Provider value={value}>
      <ExampleConsumer />
    </MyContext.Provider>
  );
}
```

### Stabilizing context value with `useMemo`

When a context value depends on state or props, wrap it in `useMemo` so the reference stays stable across renders. This prevents unnecessary re-renders in all consumers.

```tsx
// 🟢 Recommended: use useMemo to keep the context value reference stable
import { useState, useCallback, useMemo, createContext } from "react";

interface AuthContextType {
  currentUser: string | null;
  login: (user: string) => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

function App() {
  const [currentUser, setCurrentUser] = useState<string | null>(null);

  const login = useCallback((user: string) => {
    setCurrentUser(user);
  }, []);

  const contextValue = useMemo(() => ({
    currentUser,
    login,
  }), [currentUser, login]);

  return (
    <AuthContext.Provider value={contextValue}>
      <Page />
    </AuthContext.Provider>
  );
}
```

### Using the React Compiler

With the React Compiler, components are automatically compiled and optimized for reference stability in the default `infer` compilation mode, so passing object literals directly is acceptable. The `"use memo"` directive explicitly opts a component into compilation when using the `annotation` compilation mode.

```tsx
// 🔵 OK: The React Compiler automatically optimizes references
import React from "react";

const MyContext = React.createContext({});

function MyComponentProvider() {
  "use memo";
  return (
    <MyContext.Provider value={{ foo: "bar" }}>
      <ExampleConsumer />
    </MyContext.Provider>
  );
}
```

### Legitimate Uses

React Context and all its child nodes and consumers are re-rendered whenever the value prop changes. Because each JavaScript object carries its own identity, things like object expressions (`{foo: 'bar'}`) or function expressions get a new identity on every run through the component. This makes the context think it has received a new object and can cause needless re-renders and unintended consequences.

This can be a large performance hit because not only will it cause the context providers and consumers to re-render with all the elements in their subtree, the processing for the tree scan React does to render the provider and find consumers is also wasted.

---

## `@eslint-react/immutability`

### Rule Details

This rule validates that values React treats as immutable are not mutated, in two ways:

**Direct mutations.** A member assignment, update, or deletion (`x.foo = v`, `x[0]++`, `delete x.foo`) or a mutating method call (`x.push(1)`) is flagged when the mutated value's root identifier resolves — through variable-declarator aliases — to:

- A component's props (including destructured props)
- A state value returned from `useState`, `useReducer`, or a custom hook matching the `additionalStateHooks` setting
- A shallow copy of either (`const copy = { ...state }` / `const copy = [...state]`), when the mutation reaches a nested value: the copy's own top-level slots are new, but nested objects and arrays are still shared with the original
- A `for...of` iterator variable whose iterated collection resolves to one of the above (`for (const item of items)`, including member expressions like `for (const item of props.items)`): the iterator *is* each element of the collection, so mutating it mutates an element of the original in place

**Functions reaching frozen contexts.** A function that mutates a variable captured from an enclosing scope is, in effect, a mutable value: unlike a mutable array or object, the caller of the function has no way to prevent the mutation from happening once the function is invoked. This rule flags such functions when they are handed to a context that expects a stable, "frozen" value:

- Passed as a JSX prop
- Passed as an argument to a hook call
- Returned from a custom hook

Mutations to `ref`-like values (an identifier named `ref` or ending in `Ref`) are exempted, since refs are mutable by design.

### Examples

```tsx
// 🔴 Problem: `handleChange` mutates the state value in place
function Example({ initial }) {
  const [values, setValues] = useState(initial);
  const handleChange = (itemId, diff) => {
    values[itemId].confirmedQuantity = diff;
    setValues(values);
  };
}
```

```tsx
// 🔴 Problem: a shallow copy still shares nested values with the original state
function Example({ initial }) {
  const [values, setValues] = useState(initial);
  const handleChange = (itemId, diff) => {
    const copyValues = { ...values };
    copyValues[itemId].confirmedQuantity = diff; // copyValues[itemId] === values[itemId]
    setValues(copyValues);
  };
}
```

```tsx
// 🔴 Problem: the for-of iterator variable *is* each element of the state array
function Example({ initial }) {
  const [items, setItems] = useState(initial);
  for (const item of items) {
    item.done = true; // mutates an element of `items` in place
  }
}
```

```tsx
// 🟢 Recommended: copy every level along the mutated path
function Example({ initial }) {
  const [values, setValues] = useState(initial);
  const handleChange = (itemId, diff) => {
    setValues({
      ...values,
      [itemId]: { ...values[itemId], confirmedQuantity: diff },
    });
  };
}
```

```tsx
// 🔴 Problem: `fn` mutates `cache` after render
function Component() {
  const cache = new Map();
  const fn = () => {
    cache.set("key", "value");
  };
  return <Foo fn={fn} />;
}
```

```tsx
// 🟢 Recommended: use state instead of a captured mutable variable
function Component() {
  const [cache, setCache] = useState(() => new Map());
  const fn = () => {
    setCache((prev) => new Map(prev).set("key", "value"));
  };
  return <Foo fn={fn} />;
}
```

---

## `@eslint-react/globals`

### Rule Details

Global variables exist outside React's control. When you modify them during render, you break React's assumption that rendering is pure. This can cause components to behave differently between development and production, break Fast Refresh, and make your app impossible to optimize with features like React Compiler.

### Examples

### Mutating module-level variables during render

Module-level variables are shared across all component instances. Mutating them during render creates hidden shared state that React cannot track.

```tsx
// 🔴 Problem: Global counter
let renderCount = 0;
function Component() {
  renderCount++; // Mutating a global variable during render
  return <div>Count: {renderCount}</div>;
}
```

```tsx
// 🟢 Recommended: Use useState to manage the count
function Component() {
  const [clickCount, setClickCount] = useState(0);
  const handleClick = () => {
    setClickCount(c => c + 1);
  };
  return (
    <button onClick={handleClick}>
      Clicked: {clickCount} times
    </button>
  );
}
```

### Modifying `window` or DOM globals during render

Writing to browser globals during render causes side effects that leak outside the component and may behave differently between server and client.

```tsx
// 🔴 Problem: Modifying a window property
function Component({ userId }) {
  window.currentUser = userId; // Global side effect
  return <div>User: {userId}</div>;
}
```

```tsx
// 🟢 Recommended: Sync external state in an effect
function Component({ title }) {
  useEffect(() => {
    document.title = title; // Side effect moved out of the render phase
  }, [title]);
  return <div>Page: {title}</div>;
}
```

### Mutating global arrays or objects

Pushing to or modifying global collections during render makes their state unpredictable across renders and component instances.

```tsx
// 🔴 Problem: Mutating a global array
const events = [];
function Component({ event }) {
  events.push(event); // Global array mutation
  return <div>Events: {events.length}</div>;
}
```

```tsx
// 🟢 Recommended: Use Context to pass global values
function Component() {
  const user = useContext(UserContext);
  return <div>User: {user.id}</div>;
}
```

### Mutations through aliases and render helpers

Renaming a global value locally does not make it local. The rule also follows directly called helpers, because their side effects still run during render.

```tsx
const cache = {};

function Component() {
  const alias = cache;
  const updateCache = () => {
    alias.value = computeValue(); // Global mutation through an alias
  };
  updateCache(); // The helper runs during render
  return <div>{cache.value}</div>;
}
```

Helpers that run later in an effect or event handler are not treated as render-time mutations.

### Cache manipulation during render

Even caches that seem local can be mutated during render, making their contents depend on render order rather than predictable data flow.

```tsx
// 🔴 Problem: Modifying a cache during render
const cache = {};
function Component({ id }) {
  if (!cache[id]) {
    cache[id] = fetchData(id); // Mutating the cache during render
  }
  return <div>{cache[id]}</div>;
}
```

```tsx
// 🟢 Recommended: Use useMemo to compute and cache the value
function Component({ id }) {
  const data = useMemo(() => fetchData(id), [id]);
  return <div>{data}</div>;
}
```

---

## `@eslint-react/error-boundaries`

### Rule Details

Try/catch blocks can't catch errors that happen during React's rendering process. Errors thrown in rendering methods or lifecycle hooks bubble up through the component tree. Only [Error Boundaries](https://react.dev/reference/react/Component#catching-rendering-errors-with-an-error-boundary) can catch these errors.

Similarly, the `use` hook doesn't throw errors in the traditional sense — it suspends component execution. When `use` encounters a pending promise, the nearest Suspense boundary shows its fallback; when the promise rejects, the fallback of the nearest Error Boundary is displayed. A catch block around `use` would never run.

### Examples

### Wrapping JSX in try/catch

React's rendering is declarative. When you write `return <ChildComponent />`, you're describing what the UI should look like — you're not imperatively executing `ChildComponent`. If a child throws during rendering, React handles that error propagation internally through the component tree, bypassing any try/catch in JavaScript's call stack.

```tsx
// 🔴 Problem: try/catch cannot catch rendering errors in child components
function Parent() {
  try {
    return <ChildComponent />;
    //      ^^^ Use an Error Boundary to catch errors in child components.
  } catch (error) {
    return <div>Error occurred</div>;
  }
}
```

```tsx
// 🟢 Recommended: Use an Error Boundary to catch rendering errors
function Parent() {
  return (
    <ErrorBoundary fallback={<div>Error occurred</div>}>
      <ChildComponent />
    </ErrorBoundary>
  );
}
```

### Using try/catch with the `use` hook

The `use` hook doesn't throw errors in the traditional sense — it suspends component execution. When `use` encounters a pending promise, it suspends the component and lets React show a fallback. When the promise rejects, React propagates the error through the component tree to the nearest Error Boundary.

```tsx
// 🔴 Problem: The catch block will never execute
function Component({ promise }) {
  try {
    const data = use(promise);
    //           ^^^ Use an Error Boundary instead of try/catch around the 'use' hook.
    return <div>{data}</div>;
  } catch (error) {
    return <div>Failed to load</div>;
  }
}
```

```tsx
// 🟢 Recommended: Use an Error Boundary with Suspense to handle async data
function App() {
  return (
    <ErrorBoundary fallback={<div>Failed to load</div>}>
      <Suspense fallback={<div>Loading...</div>}>
        <DataComponent promise={fetchData()} />
      </Suspense>
    </ErrorBoundary>
  );
}
```

### Non-rendering operations

Try/catch is perfectly valid for synchronous operations like `JSON.parse`, `localStorage` access, or data transformations that happen before JSX is returned. It is also valid inside event handlers and effects. The rule only flags try/catch blocks that wrap JSX return statements or `use` hook calls inside component functions.

```tsx
// 🔵 OK: Synchronous data processing
function Component() {
  let data;
  try {
    data = JSON.parse(text);
  } catch (e) {
    data = null;
  }
  return <div>{data}</div>;
}
```

```tsx
// 🔵 OK: Error handling in event handlers
function Component() {
  const handleClick = () => {
    try {
      doSomething();
    } catch (e) {
      console.error(e);
    }
  };
  return <button onClick={handleClick}>Click</button>;
}
```

### Troubleshooting

### Why is the linter telling me not to wrap `use` in `try`/`catch`?

The `use` hook doesn't throw errors in the traditional sense — it suspends component execution. When `use` encounters a pending promise, it suspends the component and the nearest Suspense boundary shows a fallback; if the promise rejects, the nearest Error Boundary displays its fallback. The linter warns against `try`/`catch` around `use` to prevent confusion as the `catch` block would never run.

```tsx
// 🔴 Problem: try/catch around `use` hook
function Component({ promise }) {
  try {
    const data = use(promise); // Won't catch — `use` suspends, not throws
    return <div>{data}</div>;
  } catch (error) {
    return <div>Failed to load</div>; // Unreachable
  }
}
```

```tsx
// 🟢 Recommended: Use an Error Boundary with Suspense
function App() {
  return (
    <ErrorBoundary fallback={<div>Failed to load</div>}>
      <Suspense fallback={<div>Loading...</div>}>
        <DataComponent promise={fetchData()} />
      </Suspense>
    </ErrorBoundary>
  );
}
```

---

## `@eslint-react/exhaustive-deps`

### Rule Details

React hooks like `useEffect`, `useMemo`, and `useCallback` accept dependency arrays. When a value referenced inside these hooks is not included in the dependency array, React won't re-run the effect or recalculate the value when that dependency changes. This causes stale closures where the hook uses outdated values.

If you find yourself fighting with this rule, you likely need to restructure your code rather than suppress the warning. See [Removing Effect Dependencies](https://react.dev/learn/removing-effect-dependencies) to learn how.

### Examples

### Missing dependencies in `useEffect`

When a prop or state value is used inside `useEffect` but omitted from the dependency array, the effect will see a stale value after the component re-renders.

```tsx
import { useEffect } from "react";

function MyComponent({ userId }) {
  useEffect(() => {
    fetchUser(userId);
    //        ^^^ 'userId' is missing from the dependency array.
  }, []); // Missing 'userId'
}
```

```tsx
import { useEffect } from "react";

function MyComponent({ userId }) {
  useEffect(() => {
    fetchUser(userId);
  }, [userId]);
}
```

### Missing dependencies in `useMemo`

`useMemo` will return a cached result until its dependencies change. Omitting a dependency means the memoized value won't update when that input changes.

```tsx
import { useMemo } from "react";

function MyComponent({ items, sortOrder }) {
  const sorted = useMemo(() => {
    return items.sort(sortOrder);
    //                ^^^ 'sortOrder' is missing from the dependency array.
  }, [items]); // Missing 'sortOrder'
}
```

```tsx
import { useMemo } from "react";

function MyComponent({ items, sortOrder }) {
  const sorted = useMemo(() => {
    return items.sort(sortOrder);
  }, [items, sortOrder]);
}
```

### Missing dependencies in `useCallback`

A `useCallback` with incomplete dependencies may call a handler with stale prop or state values.

```tsx
import { useCallback } from "react";

function MyComponent({ onSave, value }) {
  const handleClick = useCallback(() => {
    onSave(value);
    //     ^^^ 'value' is missing from the dependency array.
  }, [onSave]); // Missing 'value'
}
```

```tsx
import { useCallback } from "react";

function MyComponent({ onSave, value }) {
  const handleClick = useCallback(() => {
    onSave(value);
  }, [onSave, value]);
}
```

### Adding a function dependency causes infinite loops

When a function is defined in the component body, it is recreated on every render. Adding it to a dependency array causes the effect to re-run endlessly.

```tsx
// 🔴 Problem: logItems is a new reference on every render, causing an infinite loop
function MyComponent({ items }) {
  const logItems = () => {
    console.log(items);
  };

  useEffect(() => {
    logItems();
  }, [logItems]);
}
```

In most cases, move the function call out of the effect or inline the logic directly:

```tsx
// 🟢 Recommended: Inline the logic directly into the effect
function MyComponent({ items }) {
  useEffect(() => {
    console.log(items);
  }, [items]);
}
```

If the function is genuinely needed as a stable reference, wrap it with `useCallback`:

```tsx
// 🟢 Recommended: Use useCallback to keep the function reference stable
function MyComponent({ items }) {
  const logItems = useCallback(() => {
    console.log(items);
  }, [items]);

  useEffect(() => {
    logItems();
  }, [logItems]);
}
```

### Running an effect only once on mount

You want to run an effect once on mount, but the linter complains about missing dependencies. Omitting a dependency that is used inside the effect means the effect will see a stale value when that prop changes.

```tsx
// 🔴 Problem: missing dependency causes stale closure
function MyComponent({ userId }) {
  useEffect(() => {
    sendAnalytics(userId);
  }, []); // Missing 'userId'
}
```

The recommended fix is to include the dependency. If `userId` changes and you want the effect to re-run, this is the correct behavior:

```tsx
// 🟢 Recommended: Include all dependencies
function MyComponent({ userId }) {
  useEffect(() => {
    sendAnalytics(userId);
  }, [userId]);
}
```

If you truly need to run once and read the latest value without reacting to changes, use a ref:

```tsx
// 🟢 Recommended: Use a ref as a run-once guard
function MyComponent({ userId }) {
  const sent = useRef(false);

  useEffect(() => {
    if (sent.current) return;
    sent.current = true;
    sendAnalytics(userId);
  }, [userId]);
}
```

---

## `@eslint-react/no-unnecessary-use-prefix`

### Rule Details

If your function doesn't call any Hooks, avoid the `use` prefix and write it as a regular function. This allows the function to be called anywhere, including in conditions. You should only use the `use` prefix when the function calls at least one Hook inside it.

Technically, React does not enforce this. In principle, you could make a Hook that doesn't call other Hooks, but this is often confusing and limiting. However, there may be rare cases where it is helpful, such as when you plan to add Hook calls in the future. In that case, naming it with the `use` prefix makes sense so that components won't be able to call it conditionally once Hooks are added. If you don't plan to use Hooks inside it (now or later), don't make it a Hook.

### Examples

### Using the `use` prefix without calling any Hooks

Functions with the `use` prefix are treated as Hooks and must follow Hook rules (for example, they cannot be called conditionally). If a function doesn't call any Hooks, remove the `use` prefix and make it a regular function.

```tsx
// 🔴 Problem: The function doesn't call any Hooks but uses the use prefix
function useSorted(items) {
  return items.slice().sort();
}
```

```tsx
// 🟢 Recommended: Convert it to a regular function so it can be called anywhere
function getSorted(items) {
  return items.slice().sort();
}
```

As a regular function, it can safely be called inside conditional statements:

```tsx
// 🔵 OK: Regular functions allow conditional calls
function List({ items, shouldSort }) {
  let displayedItems = items;
  if (shouldSort) {
    displayedItems = getSorted(items);
  }
  // ...
}
```

### Calling other Hooks inside the function

When a function calls at least one Hook internally, using the `use` prefix is correct and necessary.

```tsx
// 🟢 Recommended: The function calls useContext, so the use prefix is justified
function useAuth() {
  return useContext(Auth);
}
```

### Calling Hooks through tagged template literals

Hook calls written as tagged template literals (for example, Motion's `useMotionTemplate`) also count as Hook calls, so the `use` prefix remains justified.

```tsx
// 🔵 OK: useMotionTemplate is called as a tagged template literal, which counts as a Hook call
function useFilter() {
  return useMotionTemplate`blur(${10}px) saturate(${50}%)`;
}
```

### Not using Hooks now, but planning to add them later

If a function doesn't currently call any Hooks but you plan to add Hook calls later, you can keep the `use` prefix. Add a TODO comment that includes the planned Hook call — the rule treats such comments as a signal of intent and won't report the function.

```tsx
// 🔴 Problem: No Hooks are used and there is no comment explaining future plans
function useAuth() {
  return TEST_USER;
}
```

```tsx
// 🟢 Recommended: Add an explicit TODO explaining it will be replaced with a Hook later
function useAuth() {
  // TODO: Replace with this line when authentication is implemented:
  // return useContext(Auth);
  return TEST_USER;
}
```

### MDX component factory functions

Some framework conventions (such as MDX) require factory functions with the `use` prefix. These well-known functions are allowed even if they don't call any Hooks.

```tsx
// 🔵 OK: Component mapping function that follows MDX conventions
export function useMDXComponents(components) {
  return {
    ...components,
  };
}
```
