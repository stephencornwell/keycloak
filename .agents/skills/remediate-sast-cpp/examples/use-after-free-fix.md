# Example: Use-After-Free Fix (CWE-416)

## Scenario

Snyk Code flags line 112 of `src/events/dispatcher.c` — a callback function accesses a struct member after the struct has been freed in the event cleanup path.

## Vulnerable Code

```c
typedef struct {
    int id;
    char *name;
    event_callback_t callback;
    void *user_data;
} event_handler_t;

static event_handler_t *handlers[MAX_HANDLERS];
static int handler_count = 0;

int dispatch_event(int event_id) {
    for (int i = 0; i < handler_count; i++) {
        event_handler_t *h = handlers[i];
        if (h->id == event_id) {
            /* Execute the callback */
            h->callback(h->user_data);
            
            /* One-shot handler: remove after firing */
            if (h->id < 0) {  // negative ID = one-shot
                free(h->name);
                free(h);           // <-- frees the handler
                handlers[i] = NULL;
            }
            
            /* BUG: still using 'h' after it was potentially freed */
            log_event("Dispatched event %d to handler '%s'", event_id, h->name);
        }                                                         // ^^^^^^
    }                                                             // use-after-free
    return 0;
}
```

The bug: after freeing `h` for one-shot handlers, the code still accesses `h->name` in the log statement.

## Wrong Fix — just moving the log above the free

```c
if (h->id < 0) {
    log_event("Dispatched event %d to handler '%s'", event_id, h->name);
    free(h->name);
    free(h);
    handlers[i] = NULL;
}
```

This fixes the UAF for one-shot handlers, but now the log only runs for one-shot handlers, not for persistent handlers. The original code logged ALL dispatches.

## Correct Fix

```c
int dispatch_event(int event_id) {
    for (int i = 0; i < handler_count; i++) {
        event_handler_t *h = handlers[i];
        if (h == NULL) continue;  /* skip removed handlers */
        
        if (h->id == event_id || ((-h->id) == event_id)) {
            /* Execute the callback */
            h->callback(h->user_data);
            
            /* Log BEFORE potential free — capture name while still valid */
            log_event("Dispatched event %d to handler '%s'", event_id, h->name);
            
            /* One-shot handler: remove after firing */
            if (h->id < 0) {
                free(h->name);
                free(h);
                handlers[i] = NULL;
            }
        }
    }
    return 0;
}
```

Key elements:
1. **Move the log statement above the conditional free** so it runs for ALL handlers while `h` is still valid
2. **Add a NULL check** for `handlers[i]` — since we now NULL out entries, subsequent iterations or calls could encounter NULLs
3. **Preserve the original semantics** — all dispatches are logged, one-shot handlers are still cleaned up

## Alternative (C++ with smart pointers)

If the project uses C++, the ownership fix is cleaner:
```cpp
struct EventHandler {
    int id;
    std::string name;
    std::function<void(void*)> callback;
    void *user_data;
};

static std::vector<std::unique_ptr<EventHandler>> handlers;

void dispatch_event(int event_id) {
    auto it = handlers.begin();
    while (it != handlers.end()) {
        auto& h = *it;
        if (h->id == event_id) {
            h->callback(h->user_data);
            log_event("Dispatched event %d to handler '%s'", event_id, h->name.c_str());
            
            if (h->id < 0) {
                it = handlers.erase(it);  // unique_ptr handles cleanup
                continue;
            }
        }
        ++it;
    }
}
```

With `unique_ptr`, the ownership is explicit and the memory is freed automatically when erased from the vector. No manual `free()` calls means no opportunity for use-after-free.

## Analysis Checklist

When fixing a use-after-free, always ask:
1. **Who allocates this memory?** (find all `malloc`/`new` calls for this type)
2. **Who frees it?** (find all `free`/`delete` calls)
3. **Who else holds a pointer to it?** (search for assignments of this pointer to other variables, struct members, or global arrays)
4. **Can the free happen while another reference is still live?** (look at callbacks, event loops, error paths)
5. **After the fix, is the pointer set to NULL?** (prevents accidental reuse)
