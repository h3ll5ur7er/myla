# Non-reentrant actor methods

The proposal for [[MYLA-274]]: an actor method kind whose calls queue until it returns, so that it keeps its invariants across an `await`. Written on 2 December 2026 at `e70eda2`; nothing here is decided. Part of [[Project/Proposals]]. The owner set the task aside on 2026-11-05 ("no program needs one yet, and D95's warning covers the common mistake"); D107 left it "for a program that needs it". This page is the design round the task asks for, so that the choice is ready when one does.

[TOC]

## The problem

Actors are reentrant (D89 (2)): while an async method waits, the actor runs other calls, so call cycles can't deadlock, but a field checked before an `await` may have changed after it. The Concurrency page's account ([[Language/Concurrency#actors]]), as a program:

```myla fragment
actor Account {
    balance: int,
}

impl Account {
    async fun pay_out(var self, amount: int, audit: Auditor) -> bool {
        if self.balance < amount { return false }
        await audit.record(amount)
        self.balance = self.balance - amount
        return true
    }
}

// two `pay_out(80, au)` as child tasks on an account of 100
```

Both calls pass the check before either changes the balance, which ends at `-60`, interpreted and natively (three runs on several workers, one with `MYLA_THREADS=1`), and the checker warns (D95):

```
warning[reentrancy]: 'self.balance' was checked before an 'await' and is changed after it: another call to this actor may have changed it meanwhile
  --> r1.my:21:13
   |
21 |         self.balance = self.balance - amount
   |         ^^^^^^^^^^^^
note: other calls to the actor may run at this 'await'
  --> r1.my:20:9
   |
20 |         await audit.record(amount)
   |         ^^^^^^^^^^^^^^^^^^^^^^^^^^
help: check it again after the 'await', or change it before
```

The two ways out D95 names (check again after the `await`, or change before it and give back on failure) work when the invariant is one field. A method whose whole body must run as one step, a transfer that reads, awaits an external service and writes several fields, wants the actor held until it returns.

A synchronous actor method already is such a step: it has no `await`, so nothing else runs on the actor until it returns. [[MYLA-171]]'s note ("a non-reentrant method kind (no `await` inside)") describes exactly that; the kind this page is about is the one that does await.

## What the repository has

- The actors of `lib/std/` (std.http's `Tally`, `Pending` and `Sends`, std.task's `Queue` and `Tickets`) have 30 methods, none of them `async`: they keep their invariants by being synchronous and park their callers on notifiers. `examples/concurrency.my`'s `Account` has one async method. No `#allow(reentrancy)` exists in `lib/`, `selfhost/`, `tools/` or `examples/`. No program in the repository needs the kind.
- The GUI plan doesn't need it ([[Project/GUI-plan/Prerequisites]], "Not needed"); its UI task is a task with an inbox, not an actor, for the reason a non-reentrant method would have to solve ([[Project/GUI-plan/Concurrency]]).
- **A non-reentrant section can be written today**, with a notifier holding one permit (`notify_one` leaves a permit when nobody waits, [[MYLA-387]]): the method takes the permit first and gives it back in a `defer`. Interpreted, natively on several workers and in every `MYLA_SCHED` order tried (`fifo`, `seed:3`), the account then pays exactly once:

```myla
import std.task as task

actor Auditor {
    seen: int,
}

impl Auditor {
    fun record(var self, amount: int) {
        self.seen += amount
    }
}

actor Account {
    balance: int,
    // one permit: whoever took it runs `pay_out`, the others wait for it
    turn: task.Notifier,
}

impl Account {
    #allow(reentrancy)
    async fun pay_out(var self, amount: int, audit: Auditor) -> bool {
        if !await self.turn.wait() { return false }
        defer { self.turn.notify_one() }
        if self.balance < amount { return false }
        await audit.record(amount)
        self.balance = self.balance - amount
        return true
    }

    fun balance(self) -> int {
        return self.balance
    }
}

fun account(balance: int) -> Account {
    let turn = task.notifier()
    turn.notify_one()
    return Account { balance: balance, turn: turn }
}

#main
async fun main() {
    let a = account(100)
    let au = Auditor { seen: 0 }
    async let x = a.pay_out(80, au)
    async let y = a.pay_out(80, au)
    let p = await x
    let q = await y
    print(f"{p != q} {await a.balance()}")
}
// output:
// true 20
```

The waiter parks (no polling), a cancelled caller's wait gives `false` and it leaves without the turn, and the other calls of the actor (`balance`) still run while `pay_out` waits. Two costs: the warning of D95 still fires (it doesn't know about the turn), hence the `#allow(reentrancy)`; and a method that holds the turn and calls into its own actor's turn again waits for itself. Both runners report that, when nothing else runs:

```
runtime error: every task waits for another one
```

(a `move_in` holding the turn and awaiting `self.deposit`, which waits for the turn). A cycle while other tasks run isn't seen, as for any wait on a notifier ([[Language/Concurrency#waiting-until-woken]]).

## How the executor holds an actor today

- Natively an actor has an executor at the end of its cell: a running flag and a queue of frames (D92 (1)). `std.rt`'s `actor_enter` ([[lib/std/rt.my#L3695-L3727]]) takes the flag or queues the frame; `actor_leave` ([[lib/std/rt.my#L3731-L3746]]) hands the actor to the first frame queued. The lowering of an async actor method leaves the actor before each `await` and enters it again after (`leave_self`/`enter_self` around the awaits, `lower.my` lines 1691 to 1780; `enter_actor`, `leave_actor` at `lower.my:2184`).
- The interpreter has no lock at all: "Actors need no lock: one task runs at a time, and a method that waits doesn't hold its actor (reentrancy)" (`interp.my`, at `run_async`). Holding an actor across an `await` there means a new state: which task holds each actor and which wait for it.

## What other languages do

- **Swift** actors are reentrant; non-reentrant actors and methods were discussed with SE-0306 as a future direction and not adopted, for the deadlocks they bring; the advice is the same as D95's (check again after the `await`) or a serial queue of tasks.
- **Orleans** grains are non-reentrant by default: a call waits until the running one has finished, awaits included; `[Reentrant]` and `[AlwaysInterleave]` relax it, and call cycles end in a timeout.
- **Akka** and **Erlang**: a message is processed to its end before the next one; an `ask` or `gen_server:call` to oneself, or in a cycle, deadlocks until its timeout.

What informs the choice: the systems that hold an actor across a wait all pay with deadlocks on cycles and answer them with timeouts; Myla chose reentrancy for that reason (D89 (2)), and its runtime already reports the case where every task waits.

## Alternatives

### A. A method kind: `exclusive async fun`

```myla fragment
impl Account {
    exclusive async fun pay_out(var self, amount: int, audit: Auditor) -> bool {
        if self.balance < amount { return false }
        await audit.record(amount)      // other calls to this account wait here
        self.balance = self.balance - amount
        return true
    }
}
```

- Rules: an `exclusive` method holds its actor from its start to its end, across its awaits: every other call into the actor, exclusive or not, queues until it returns. Only an async method of an actor may be `exclusive` (a synchronous one already is). Inside it, a call into the same actor that would need the actor (an async method of `self`, or a call on a handle to the same actor) waits for itself: the checker refuses the direct form (`await self.m()` of an async method), and a call through another handle or another actor's call back is the runtime's `every task waits for another one` when nothing else runs, a hang otherwise. D95's warning doesn't apply inside an exclusive method. `exclusive` is a soft keyword before `async`.
- Checker: the method kind on `FunData` (a flag, so `astcache.my` changes), the placement rules, the refusal of a direct self-call, and `Reentrancy` skipping such methods.
- Native: `Lower` doesn't emit `leave_self`/`enter_self` around the awaits of an exclusive method, so the frame keeps the actor while it is suspended and every caller queues in `actor_enter` as it does behind a busy synchronous method. No new runtime routine. The executor's check that every task waits must count frames queued on an actor whose holder waits (to be measured: today a frame queued on an actor is always behind a running one).
- Interpreter: a holder per actor and a queue of waiting tasks, a task entering a held actor parks, the holder's return wakes the first; the "every task waits" detection counts those waits.
- Breaks: nothing.
- Cost: medium: a keyword in the grammar and the tools, the checker's rules, a new state in the interpreter's scheduler, a change to the lowering, and the concurrency stress tests run on it (a program with a call cycle through an exclusive method, on 1 to 16 workers, in every `MYLA_SCHED` order).

### B. A whole actor non-reentrant: `#exclusive actor`

- Rules: every async method of the actor is exclusive (A's rule for each); the actor's calls are served one at a time, start to end, as Orleans' grains are by default.
- Costs and breaks: as A; the mental model is simpler (an actor is a queue of whole calls), and every call cycle through such an actor deadlocks, which reverses D89 (2) for it. An attribute on an actor is refused today (`type_actor_attributes`), which would be relaxed for this one.

### C. A library turn in std.task

```myla fragment
// std.task
pub fun turn() -> Turn                  // a notifier with one permit
impl Turn {
    async fun take(self) -> bool        // false when cancelled or closed
    fun give(self)
}

// a program
async fun pay_out(var self, amount: int, audit: Auditor) -> bool {
    if !await self.turn.take() { return false }
    defer { self.turn.give() }
    …
}
```

- Rules: none change in the language. `Turn` is the pattern above with names: a notifier made with its permit, `take` its `wait`, `give` its `notify_one`; a semaphore (`task.semaphore(n)`) is the same with `n` permits. D95 learns one thing: a method that takes a turn at its start and gives it back in a `defer` isn't warned about (or the warning's help names the turn).
- Breaks: nothing.
- Cost: small: a struct and three functions in `lib/std/task.my` over the notifier's primitives, its page section, `#test` cases on both runners; the D95 change is a few lines of `Reentrancy` in `checker.my` if wanted. The self-wait is the program's to avoid, and the runtime reports it as for any notifier.

### D. Nothing: D95's warning and the notifier pattern, documented

- Rules: none. [[Language/Concurrency]] gets the program above as the way to hold an actor across an `await`.
- Cost: a paragraph and a tested block.

## Recommendation

**C, with D's documentation now.** The pattern works today in every runner, parks its waiters, respects cancellation and is reported by the runtime when it waits for itself; a named `Turn` makes it a two-line idiom and costs neither the language nor the interpreter's scheduler. A and B buy the same behaviour with a keyword, a new state in the interpreter and a change to the lowering, and they bring back the deadlocks D89 (2) chose reentrancy to avoid, for a kind no program in the repository needs. If a program later shows that the turn is too easy to forget, A (per method) is the form to add, not B.

## The decision, as it would be worded

| # | Date | Decision | Rationale |
|---|------|----------|-----------|
| D3xx | 2026-12-.. | **No non-reentrant method kind; a turn in std.task holds an actor across an `await`** ([[MYLA-274]], D89 (2), D95). `task.turn()` is a notifier made with one permit: `await t.take()` at a method's start (false when the task is cancelled), `t.give()` in a `defer`; the actor's other calls run meanwhile but wait for the turn if they take it. D95 doesn't warn inside a method that takes a turn at its start and gives it back in a `defer`. A method that holds the turn and waits for it again waits for itself, which the runtime reports when every task waits | The owner's choice of option C of [[Project/Proposals/Non-reentrant-actor-methods]]. The pattern runs today on both runners (a notifier's permit, MYLA-387); a method kind would need a new scheduler state in the interpreter and a lowering change, and would bring back the deadlocks D89 (2) avoided, for a need no program in the repository has (std's actors have no async method) |

## Staged plan

1. **Docs** (D): the program above on [[Language/Concurrency]], after D95's paragraph, as a tested block. No code.
2. **std.task's `Turn`** (C): `turn()`, `take`, `give`, perhaps `semaphore(n)`; the test first (`#test` cases in `lib/std/task.my`: two takers, one waits; a cancelled taker gets `false` and doesn't hold it; a give with nobody waiting leaves the turn free), `myla test lib/std/task.my --stdlib lib` and `--native`, a program in `test_concurrency_stress.py` (the account above on 1 to 16 workers, every `MYLA_SCHED` order). std.task isn't compiled by the seed, and the turn uses only the notifier's existing primitives: no `Stage:` commit.
3. **D95 and the turn** (optional): `Reentrancy` in `checker.my` recognises the take-then-`defer`-give shape; an error-corpus pair (warned without the turn, silent with it).
4. Only if a program needs it later: A, its own proposal round with the measurements of the executor's "every task waits" check on actor queues.

## Open questions for the owner

1. C and D (recommended), D alone, or a language kind (A per method, B per actor)?
2. The name: `task.turn()` with `take`/`give`, or `task.lock()`/`acquire`/`release`, or a `task.semaphore(n)` only?
3. Should D95 stay quiet inside a method that holds a turn (recommended), or keep warning and let `#allow(reentrancy)` say it?
