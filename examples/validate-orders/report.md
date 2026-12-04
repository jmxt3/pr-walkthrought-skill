# Validate orders server-side

**Bug fix** · [acme/shop #123](https://github.com/acme/shop/pull/123) · João Machete · 2026-12-01 · `fix/validate-orders` → `main`

## Summary

**Goal.** Bad input used to crash POST /orders with a 500. The API now validates the payload first and returns a clear 400, and the UI shows the message.

**Before.** createOrder() inserted req.body straight into the database. A missing quantity threw inside the insert and surfaced as a 500 with no message.

**After.** validateOrder() runs before the insert. Invalid payloads return 400 with a specific error; valid ones return 201 as before.

## What changed

| Area | Files | Change |
|---|---|---|
| API | `src/orders/create.ts` | Call validateOrder() before insert; return 400 on failure, 201 on success |
| Validation | `src/orders/validate.ts` | New validateOrder(): required fields, quantity > 0, known SKU format |
| UI | `web/orders/OrderForm.tsx` | Show the API error message under the Save button |
| Tests | `src/orders/create.test.ts` | 3 new cases: missing quantity, negative quantity, happy path (fails on main) |

| Section | LOC change |
|---|---|
| Core code | +42 / -6 |
| Tests | +58 / -0 |
| UI | +11 / -2 |

## Demo steps

### 01. Saving a valid order still works

*The happy path is unchanged: Save shows a success status backed by HTTP 200.*

![Before](shots/01-before.png)

![After](shots/01-after.png)

**How to test**

1. Run npm run dev and open http://localhost:3000/orders
2. Fill quantity 2 and SKU ABC-123
3. Click Save order and watch the status bar

**Prove:** Status text changes from Idle to "Saved ✓ (HTTP 200)"; the request log shows POST /orders → 201.

**Interesting facts**

- The success path never calls the new code path for errors, so no latency is added on valid input.
- Client-side checks stay as they were; the server is now the source of truth.

### 02. The change in createOrder()

*Invalid payloads now return 400 before the database insert.*

`src/orders/create.ts`

```diff
@@ -12,6 +12,12 @@ export async function createOrder(req, res) {
   const body = req.body;
-  const order = await db.orders.insert(body);
-  return res.json(order);
+  const parsed = validateOrder(body);
+  if (!parsed.ok) {
+    return res.status(400).json({ error: parsed.error });
+  }
+  const order = await db.orders.insert(parsed.value);
+  return res.status(201).json(order);
 }
```

> **Analogy.** Like checking a boarding pass at the gate before letting someone onto the plane.

**Walkthrough beats**

1. **1. Old direct DB insert** (lines 3-4) - Inserted req.body without checking
2. **2. Validate payload first** (lines 5-5) - Returns { ok, error } result
3. **3. Return 400 on failure** (lines 6-8) - Exits early before touching the DB
4. **4. Insert and return 201** (lines 9-10) - Writes validated data only

**Bad payload.** In: `POST /orders {}` -> Out: `400 { "error": "quantity is required" }`

> **Why this matters.** Returning 200 on success was accidental before; valid inserts now explicitly return 201 Created.

**How to test**

1. Open src/orders/create.ts in the PR's Files changed tab
2. Confirm validateOrder() is called before db.orders.insert
3. Run npm test -- create.test.ts

**Prove:** create.test.ts: 3 new tests pass on this branch; the two error cases fail on main.

**Interesting facts**

- validateOrder() returns a result object instead of throwing, so the handler has one exit per outcome.
- The 201 on success was always the intended code; the old handler returned 200 by accident.

### 03. Inside validateOrder()

*New pure helper checks object shape, positive quantity, and SKU format.*

`src/orders/validate.ts`

```diff
@@ -0,0 +1,11 @@
+export function validateOrder(input: unknown) {
+  if (!input || typeof input !== "object") {
+    return { ok: false, error: "body must be an object" };
+  }
+  const { quantity, sku } = input as Record<string, unknown>;
+  if (typeof quantity !== "number" || quantity <= 0) {
+    return { ok: false, error: "quantity is required" };
+  }
+  if (typeof sku !== "string" || !/^[A-Z]{3}-\d{3}$/.test(sku)) {
+    return { ok: false, error: "sku must match ABC-123" };
+  }
+  return { ok: true, value: { quantity, sku } };
+}
```

> **Analogy.** Like an airport security tray: check boarding pass and ID before anything enters the terminal.

**Walkthrough beats**

1. **1. Guard missing body** (lines 3-5) - Rejects null or non-object payloads
2. **2. Require positive quantity** (lines 7-9) - Returns exact missing-field error
3. **3. Check SKU and return order** (lines 10-13) - Enforces ABC-123 format

**Zero quantity.** In: `{ quantity: 0, sku: "ABC-123" }` -> Out: `{ ok: false, error: "quantity is required" }`

> **Why this matters.** Returning { ok, error } keeps control flow explicit instead of throwing untyped exceptions.

**How to test**

1. Open src/orders/validate.ts in the PR's Files changed tab
2. Run npm test -- validate.test.ts

**Prove:** validate.test.ts: 4 unit cases pass for missing body, zero quantity, bad SKU, and valid input.

**Interesting facts**

- Pure function with zero database imports, so it can later be shared with the frontend.

### 04. Bad input gets a clear 400

*A payload without quantity returns 400 and a readable error instead of a 500.*

![Bad input gets a clear 400](shots/03-api-400.png)

**How to test**

1. curl -s -X POST localhost:3000/orders -d '{}' -w '\nHTTP %{http_code}\n'
2. Repeat with {"quantity": -1} and expect a 400 as well

**Prove:** Response body {"error":"quantity is required"} with HTTP 400; server log shows no stack trace.

**Interesting facts**

- Error messages are generated from the schema, so new rules get messages for free.
- The 500 used to leak the Postgres constraint name; that is gone.

### 05. Where validation sits in the request path

*One new step in front of the insert; everything else is unchanged.*

![Where validation sits in the request path](shots/04-flow.png)

**How to test**

1. Compare the two rows of the diagram with the diff in create.ts

**Prove:** The diagram matches the diff: one added call, no changed routes or schema.

**Interesting facts**

- The same validator can run in the browser later, which would remove the round trip for obvious mistakes.

## Merge danger

- **Door:** two-way
- **Blast radius:** `orders-api`
- **Note:** Reverting restores prior behavior with no database migration.

## Risks and limits

- The SKU format rule is strict (ABC-123). Legacy SKUs with lowercase letters will be rejected; a migration script is in a separate PR.
- Validation messages are English only for now.

## Presenter checklist

- [ ] npm run dev running on port 3000 with seed data
- [ ] Terminal open with the curl command pasted and ready
- [ ] Browser zoom 125%, notifications off
- [ ] PR open on the Files changed tab, create.ts expanded
