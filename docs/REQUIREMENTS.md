# Acceptance matrix

The IDs group assessment requirements. The verification tables below map those requirements to the implemented tests. Owner-authored submission evidence remains pending under DOC-1.

| ID | Operation | Acceptance cases |
|---|---|---|
| AUTH-1 | Register | Valid account, malformed input, normalized duplicate email, Argon2 hash, reject supplied role, safe profile |
| AUTH-2 | Login | Valid and invalid credentials, signed expiring JWT, invalid/expired tokens rejected on every protected route, admin provisioned only via CLI |
| EVENT-1 | Create | Admin only, globally unique normalized code, nonnegative price and integer availability, timezone required |
| EVENT-2 | List | Signed in, active upcoming only, chronological order, include sold-out events |
| EVENT-3 | Search | Same access and visibility as list, each filter and combinations, case, inclusive bounds, inverted range, empty matches |
| EVENT-4 | Update | Admin only, unchanged code accepted, collision rejected, preserve historical price, reject direct inventory overwrite |
| EVENT-5 | Delete | Admin only, confirmed bookings block deletion, soft delete otherwise, preserve history and code |
| EVENT-6 | Add seats | Admin only, positive strict integer, reject deleted event, overflow and invalid quantities, concurrent increments preserved |
| BOOK-1 | Book | Signed in, allow one or exactly remaining, reject insufficient stock, deleted event, at/after start and invalid quantities, immutable unit price and total |
| BOOK-2 | History | Only caller's confirmed and cancelled bookings, event info and stored prices, predictable order |
| BOOK-3 | Cancel | Owner only, confirmed and before start, restore once, reject repeated or simultaneous cancellation |
| TX-1 | Atomicity | Independent PostgreSQL connections race for 4 and 3 of 5 seats, add/book and cancel/book races, injected failure rolls back both writes |
| DB-1 | Persistence | Fresh migration and repeat upgrade, restart, foreign keys, uniqueness, quantity/price/status constraints, isolated test DB |
| UI-1 | User journey | Register/login, protected navigation, filters, quantity and total, disable sold-out/started actions, cancel and refresh, expired session |
| UI-2 | Admin journey | Role guard, create/edit/delete/add seats, conflicts, inline validation |
| UI-3 | Accessibility | Phone and desktop, keyboard, focus, labels, loading, errors and empty states |
| DOC-1 | Submission | Runnable README, real screenshots, test report, original AI histories, commit attribution, owner's reflection |

Strict quantities reject missing values, null, booleans, numeric strings, fractions, integral floats, zero, negatives and overflow. Deployment is optional. Payments and assigned seating are outside the assessment scope.

Phase 3 evidence is under backend/tests. test_api_auth.py covers AUTH-1/2, test_api_events.py covers token rejection and EVENT-1/2/4/5/6, and test_api_search.py covers EVENT-3. test_api_book.py, test_api_cancel.py and test_api_history.py cover BOOK-1/3/2 respectively. Booking and cancellation tests also cover TX-1 through independent PostgreSQL connections and injected write failures.

| Verified requirement | Executable tests in backend/tests |
|---|---|
| Register, login, normalized duplicate race, token validation | test_register_login_and_race, test_token_validation |
| Event create/list/update/delete/add-seats, permissions and conflicts | test_event_lifecycle, test_booking_rules, test_mixed_writers_and_restore_overflow |
| Search with independent and combined filters | test_search_filters |
| Book under inventory, time and transaction constraints | test_booking_rules, test_competing_bookings, test_event_start_rechecked_after_row_lock |
| Owner cancellation, rollback, mixed writers, historical totals | test_cancel_rules_and_double_cancel, test_mixed_writers_and_restore_overflow, test_private_booking_history |
| Customer and admin journeys with both viewport sizes | browser_journeys.py::test_booking_and_admin_journeys |
