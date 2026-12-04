# Script: Validate orders server-side

**Opening.** This pull request adds server-side validation to the orders endpoint, so bad input returns a clear four hundred instead of crashing with a five hundred.

## 01. Saving a valid order still works

**Say.** Let's start with the happy path, because nothing should change here. On the orders page the status starts idle. When I click Save, the status reads Saved with HTTP two hundred, exactly as before this change.

**Do.** Run npm run dev and open http://localhost:3000/orders → Fill quantity 2 and SKU ABC-123 → Click Save order and watch the status bar

**Prove.** Status text changes from Idle to "Saved ✓ (HTTP 200)"; the request log shows POST /orders → 201.

## 02. The change in createOrder()

**Say.** Here is the core of the change, in create dot t s. Instead of inserting the request body directly, we call validate Order first. If validation fails we return a four hundred with the specific error and never reach the insert. On success we insert the parsed value and return a two oh one.

**Do.** Open src/orders/create.ts in the PR's Files changed tab → Confirm validateOrder() is called before db.orders.insert → Run npm test -- create.test.ts

**Prove.** create.test.ts: 3 new tests pass on this branch; the two error cases fail on main.

## 03. Inside validateOrder()

**Say.** The validator itself lives in validate dot t s. First it ensures the body is an object. Next it checks that quantity is a positive number, then verifies the SKU matches three letters and three digits. Only then does it return ok true with the typed order.

**Do.** Open src/orders/validate.ts in the PR's Files changed tab → Run npm test -- validate.test.ts

**Prove.** validate.test.ts: 4 unit cases pass for missing body, zero quantity, bad SKU, and valid input.

## 04. Bad input gets a clear 400

**Say.** Now the bug itself. I post an empty body to slash orders with curl. Before this change that was a five hundred with no message. Now the API answers four hundred and tells us exactly what is missing: quantity is required.

**Do.** curl -s -X POST localhost:3000/orders -d '{}' -w '\nHTTP %{http_code}\n' → Repeat with {"quantity": -1} and expect a 400 as well

**Prove.** Response body {"error":"quantity is required"} with HTTP 400; server log shows no stack trace.

## 05. Where validation sits in the request path

**Say.** Structurally this is one new step. The form still posts to the same endpoint. validate Order now sits in front of the insert, and only valid requests continue to the database. Nothing else in the path moved.

**Do.** Compare the two rows of the diagram with the diff in create.ts

**Prove.** The diagram matches the diff: one added call, no changed routes or schema.

## Closing

To recap: orders are validated before they touch the database, invalid input returns a clear four hundred, and the happy path is unchanged. The one follow-up is sharing the validation schema with the frontend.
