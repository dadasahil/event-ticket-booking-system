# Ticket Booking System: Internal Working, Transactions, Concurrency and Overselling

**Purpose:** Supplementary learning record for the Incubyte Software Craftsperson Apprentice assessment.  
**Source:** Conversation text supplied by the user.  
**Scope note:** This document organizes the supplied discussion. It is a learning explanation, not proof that every technique described is implemented in the user's project. The supplied conversation ended partway through a practical knowledge test; the missing portion is not reconstructed.

---

## 1. Complete ticket-booking process

Imagine an event with:

| Field | Value |
|---|---:|
| Event ID | 101 |
| Total tickets | 100 |
| Booked tickets | 40 |
| Available tickets | 60 |
| Ticket price | ₹500 |

A customer, Rahul, wants two tickets. The intended flow is:

1. Rahul selects the event and ticket quantity in the React interface.
2. React sends a booking request to the backend.
3. FastAPI receives the request.
4. The backend validates the customer and request.
5. PostgreSQL safely checks and reserves inventory.
6. A booking record is created.
7. The database transaction commits.
8. FastAPI returns the result.
9. React displays the booking confirmation.

The availability calculation is:

`Available = Total - Booked`

For this example: `100 - 40 = 60`. Rahul requests two tickets, so the quantity is within the displayed availability. However, a frontend or preliminary backend check alone is not sufficient: the check and reservation must be protected against concurrent requests in the database.

## 2. How availability is represented

An illustrative `events` table could contain:

| id | event_name | total_tickets | available_tickets |
|---:|---|---:|---:|
| 101 | Technology Conference | 100 | 60 |
| 102 | Music Night | 200 | 150 |

The `available_tickets` value represents the remaining inventory. A robust implementation must update it safely when bookings happen concurrently.

## 3. Request from React to FastAPI

When Rahul chooses two tickets, the frontend might send:

```http
POST /api/bookings
Content-Type: application/json
Authorization: Bearer <token>
```

```json
{
  "event_id": 101,
  "quantity": 2
}
```

`POST` is used because the request creates a booking resource.

A simplified FastAPI route might look like:

```python
from fastapi import APIRouter

router = APIRouter()

@router.post("/bookings")
def create_booking():
    return {"message": "Booking request received"}
```

This is only a placeholder route. A real endpoint must accept and validate request data, identify the authenticated user, and call the booking service.

Pydantic can validate that the requested quantity is positive:

```python
from pydantic import BaseModel, Field

class BookingRequest(BaseModel):
    event_id: int
    quantity: int = Field(gt=0)
```

`gt=0` means greater than zero. The backend should also validate any applicable maximum booking quantity and whether the event is still bookable. If the event does not exist, an appropriate response is HTTP 404.

## 4. Database transactions and ACID

A booking commonly requires at least two related database changes:

- Reduce the event's available ticket count.
- Insert the booking record.

These changes should succeed or fail together. Otherwise, inventory could be reduced without a corresponding booking.

A transaction groups database operations into one logical unit. The ACID properties are:

- **Atomicity:** All operations in the transaction succeed together, or the transaction is rolled back.
- **Consistency:** Database rules remain valid, such as inventory never becoming negative.
- **Isolation:** Concurrent transactions are controlled so they do not produce invalid results.
- **Durability:** Once committed, the data remains stored even if the application restarts.

A simplified SQLAlchemy transaction illustration:

```python
try:
    db.add(booking)
    event.available_tickets -= 2
    db.commit()
except Exception:
    db.rollback()
    raise
```

Important: this demonstrates commit and rollback, but by itself it is **not concurrency-safe**. The inventory check/update must also be protected from simultaneous booking requests.

| SQLAlchemy operation | Purpose |
|---|---|
| `db.add()` | Adds an object to the session |
| `db.commit()` | Commits the transaction |
| `db.rollback()` | Rolls back uncommitted changes |

## 5. Concurrency and race conditions

**Concurrency** means multiple operations are in progress during overlapping periods. For example, Rahul and Arjun may try to book the last two tickets at nearly the same time.

A **race condition** occurs when the outcome depends on the timing or order of concurrent operations.

An unsafe sequence can be:

1. Two tickets remain.
2. Rahul reads availability as two.
3. Arjun also reads availability as two.
4. Both independently decide that two tickets are available.
5. Both create bookings.

The result can be four tickets booked when only two existed. This is **overselling**.

Interview explanation:

> A race condition occurs when concurrent operations access or modify shared data and produce an unexpected result because of their execution order. In ticket booking, it can cause overselling when two customers read the same available inventory before either reservation is committed.

## 6. Preventing overselling: atomic conditional UPDATE

A useful PostgreSQL technique is to combine the availability condition and inventory deduction in one statement:

```sql
UPDATE events
SET available_tickets = available_tickets - 2
WHERE id = 101
  AND available_tickets >= 2
RETURNING available_tickets;
```

What each part does:

- `UPDATE events`: modifies the event row.
- `SET available_tickets = available_tickets - 2`: deducts two tickets.
- `WHERE id = 101`: targets the requested event.
- `AND available_tickets >= 2`: updates only if enough tickets remain.
- `RETURNING available_tickets`: returns the updated availability.

When two transactions try this against the same row, PostgreSQL coordinates the conflicting updates. After one update succeeds, the other evaluates the condition against the current row value. If no tickets remain, the second update affects zero rows.

This is a strong approach for quantity-based/general-admission inventory. The inventory update and booking insertion must be in the same transaction so that a failed booking insert also rolls back the deduction.

## 7. Preventing overselling: SELECT FOR UPDATE

Another approach is row-level locking:

```sql
SELECT *
FROM events
WHERE id = 101
FOR UPDATE;
```

`FOR UPDATE` locks the selected row for the transaction. A conflicting transaction that tries to lock or update that row must wait until the lock is released.

Illustrative sequence:

1. Rahul starts a transaction and selects the event `FOR UPDATE`.
2. PostgreSQL locks the event row.
3. Arjun tries to lock the same row and waits.
4. Rahul checks availability, deducts tickets, creates the booking and commits.
5. PostgreSQL releases the lock.
6. Arjun proceeds and sees the updated availability.

| Technique | Typical use |
|---|---|
| Atomic conditional `UPDATE` | Simple inventory deduction in one statement |
| `SELECT FOR UPDATE` | More complex multi-step booking rules that need a locked row |
| Unique database constraint | Preventing duplicate reservations for a specific seat |

These are alternative tools for different situations; every booking does not need both an atomic update and an explicit row lock.

## 8. Illustrative SQLAlchemy booking service

The supplied discussion included this simplified example:

```python
from sqlalchemy import update
from sqlalchemy.orm import Session

def book_tickets(db: Session, user_id: int,
                 event_id: int, quantity: int):

    if quantity <= 0:
        raise ValueError("Invalid ticket quantity")

    try:
        result = db.execute(
            update(Event)
            .where(
                Event.id == event_id,
                Event.available_tickets >= quantity
            )
            .values(
                available_tickets=
                Event.available_tickets - quantity
            )
            .returning(Event.available_tickets)
        )

        remaining = result.scalar_one_or_none()

        if remaining is None:
            raise ValueError("Tickets unavailable")

        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            quantity=quantity
        )

        db.add(booking)
        db.commit()

    except Exception:
        db.rollback()
        raise
```

This is illustrative, not a drop-in implementation. It assumes valid `Event` and `Booking` models and a correctly managed SQLAlchemy session. Production code should also handle missing events distinctly from insufficient inventory, validate event timing and booking limits, store the correct price snapshot if required, and return a well-defined booking response.

| Code | Responsibility |
|---|---|
| `db.execute()` | Executes the SQLAlchemy statement |
| `.where()` | Applies event and availability conditions |
| `.values()` | Defines the inventory deduction |
| `.returning()` | Requests the updated availability from PostgreSQL |
| `scalar_one_or_none()` | Retrieves the returned scalar or `None` |
| `db.add()` | Adds the booking object to the session |
| `db.commit()` | Commits both changes in the transaction |
| `db.rollback()` | Rolls back changes if the transaction fails |

## 9. Cancellation workflow

Suppose a booking record is:

| booking id | user id | event id | quantity | status |
|---:|---:|---:|---:|---|
| 501 | 1 | 101 | 2 | confirmed |

If Rahul cancels, the backend should:

1. Find the booking.
2. Verify that Rahul owns it (or that the caller has authorized administrative permission).
3. Verify that it is still cancellable, including any event-start restriction.
4. Change its status to `cancelled`.
5. Restore the two tickets to inventory.
6. Commit the status change and inventory restoration together.

A cancelled record can be retained for booking history, refund tracking, customer support, auditing and reporting rather than being deleted.

## 10. Duplicate cancellation and idempotency

If cancellation simply adds tickets back every time the endpoint is called, a repeated request can incorrectly increase inventory.

For example, if availability is eight and a two-ticket booking is cancelled twice, naive logic could produce ten and then twelve, even though only ten tickets should be available.

Use a conditional state transition, conceptually:

```sql
UPDATE bookings
SET status = 'cancelled'
WHERE id = 501
  AND user_id = 1
  AND status = 'confirmed'
RETURNING event_id, quantity;
```

Only the transaction that successfully changes the booking from `confirmed` to `cancelled` should restore inventory. If no row is returned, the booking may be absent, owned by someone else, or already cancelled. The status transition and inventory restoration must occur in the same transaction.

**Idempotency** means repeating an operation does not cause additional unintended effects. Cancelling an already-cancelled booking must not restore tickets again.

## 11. General admission versus assigned seating

These are different booking models.

**General admission:** A customer requests a quantity, such as two tickets from an event with 100 available tickets. Inventory is counted at event level.

**Assigned seating:** A customer selects specific seats, such as A1 and A2. The system must ensure that the same seat cannot be actively reserved by two customers.

An illustrative schema might have:

- `seats(id, event_id, seat_number)`
- `seat_bookings(id, seat_id, user_id, status)`

A possible PostgreSQL partial unique index is:

```sql
CREATE UNIQUE INDEX unique_active_seat_booking
ON seat_bookings (seat_id)
WHERE status IN ('held', 'confirmed');
```

This prevents more than one active (`held` or `confirmed`) booking for the same seat. A cancelled booking no longer occupies that active-seat constraint.

Atomic inventory updates are useful for quantity-based tickets. Unique constraints and appropriate transaction handling are especially important for assigned seats.

## 12. Payment and temporary reservations

If a customer must pay, the application should not assume payment will always succeed. A common design is a temporary inventory hold:

1. Customer selects tickets.
2. Inventory is temporarily reserved.
3. Payment begins through the payment provider.
4. If payment succeeds, the booking becomes confirmed.
5. If payment fails or the hold expires, the reservation is released.

Possible statuses:

| Status | Meaning |
|---|---|
| `pending` | Booking request created |
| `held` | Inventory temporarily reserved |
| `confirmed` | Booking/payment confirmed |
| `cancelled` | Booking cancelled |
| `expired` | Temporary hold expired |

A production payment integration also needs verified payment webhooks, idempotency keys and reconciliation. Do not keep a PostgreSQL transaction open while waiting for a customer to complete an external payment. Commit a time-limited hold, then manage payment and expiry separately.

## 13. Database constraints

Application validation is useful, but important rules should also be enforced by the database.

Example inventory constraint:

```sql
ALTER TABLE events
ADD CONSTRAINT positive_inventory
CHECK (available_tickets >= 0);
```

Example booking quantity constraint:

```sql
ALTER TABLE bookings
ADD CONSTRAINT positive_quantity
CHECK (quantity > 0);
```

Constraints provide another layer of protection because database data may be changed by multiple application requests, scripts or services.

## 14. Problem-and-solution revision table

| Problem | Possible protection |
|---|---|
| Invalid ticket quantity | Pydantic validation and database constraints |
| Event does not exist | Event lookup and HTTP 404 |
| Not enough tickets | Conditional database update |
| Two users book the last tickets | Atomic update or row-level locking |
| Booking insert fails after inventory deduction | Transaction and rollback |
| Same seat booked twice | Unique constraint for active seat reservations |
| Customer cancels twice | Conditional state transition and idempotency |
| Booking belongs to another user | Backend authorization |
| Payment fails after ticket hold | Hold expiry and inventory release |

## 15. Incubyte interview questions from the discussion

**Q1. What happens internally when a customer books a ticket?**  
The frontend sends a booking request to FastAPI. The backend validates the request, checks availability, creates a booking and updates inventory using a database transaction.

**Q2. What is concurrency?**  
Concurrency is the execution of multiple operations during overlapping periods, such as multiple customers booking tickets simultaneously.

**Q3. What is a race condition?**  
A race condition occurs when the result of concurrent operations depends on their execution timing, potentially causing incorrect data.

**Q4. What is overselling?**  
Overselling occurs when the system confirms more tickets than the available inventory.

**Q5. How do you prevent overselling?**  
By using atomic conditional updates, database row locking and appropriate transaction handling.

**Q6. What is a database transaction?**  
A transaction groups database operations into a single logical unit, ensuring they succeed or fail together.

**Q7. What is rollback?**  
Rollback undoes the uncommitted changes made within a transaction.

**Q8. What is the difference between atomic UPDATE and SELECT FOR UPDATE?**  
An atomic update checks and modifies inventory in one statement. `SELECT FOR UPDATE` locks a row so that a transaction can safely perform multiple related operations.

**Q9. Why should we not delete cancelled bookings?**  
Keeping cancelled records preserves booking history and supports auditing, refunds and reporting.

**Q10. How do you prevent duplicate seat bookings?**  
By enforcing a database uniqueness rule for active reservations on each seat, alongside appropriate transaction handling.

---

## 16. Practical knowledge test — source truncation

The supplied conversation begins a five-question practical knowledge test, but the pasted source ends during Question 1:

> An event has 5 tickets remaining. Rahul requests 3 and Arjun reques...

The rest of the question and the remaining test questions were not included in the supplied text, so they are intentionally not reconstructed here.

---

## Important implementation reminder

The examples in this learning record explain common engineering techniques. They do not establish that the user's own repository implements each technique. Before describing a technique as implemented in an interview, verify the actual project code, database constraints, tests and runtime behavior.
