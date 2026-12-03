---
id: DEMO-3
title: Build cards only where they show
type: improvement
status: review
priority: medium
labels: [ui, performance]
---
A column of hundreds of cards builds the few it shows. The list is [[src/views/column.my#L1-L20]] in the real app.

- [x] Rows of one height
- [x] Built while shown

## Evidence

A column of 600 cards keeps about 20 alive.
