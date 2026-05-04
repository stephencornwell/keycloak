# Example: Buffer Overflow Fix (CWE-120)

## Scenario

Snyk Code flags line 45 of `src/auth/login.c` — `strcpy(username_buf, input)` where `username_buf` is a fixed 64-byte array and `input` comes from user input with no length check.

## Vulnerable Code

```c
#define MAX_USERNAME 64

int process_login(const char *input) {
    char username_buf[MAX_USERNAME];
    strcpy(username_buf, input);  // <-- FLAGGED: no bounds check
    
    return validate_user(username_buf);
}
```

## Wrong Fix #1 — strncpy without null termination

```c
int process_login(const char *input) {
    char username_buf[MAX_USERNAME];
    strncpy(username_buf, input, MAX_USERNAME);  // BUG: if strlen(input) >= 64,
                                                  // username_buf is NOT null-terminated
    return validate_user(username_buf);
}
```

`strncpy` does NOT add a null terminator if the source is >= n bytes. `validate_user` will read past the buffer.

## Wrong Fix #2 — off-by-one in size calculation

```c
int process_login(const char *input) {
    char username_buf[MAX_USERNAME];
    strncpy(username_buf, input, MAX_USERNAME);
    username_buf[MAX_USERNAME] = '\0';  // BUG: writes one byte PAST the buffer
                                         // (index 64 in a 64-byte array)
    return validate_user(username_buf);
}
```

Array index `MAX_USERNAME` is out of bounds (valid indices are 0 to MAX_USERNAME-1).

## Correct Fix

```c
int process_login(const char *input) {
    char username_buf[MAX_USERNAME];
    
    /* Reject input that won't fit, leaving room for null terminator */
    if (input == NULL || strlen(input) >= MAX_USERNAME) {
        return AUTH_ERR_INVALID_INPUT;
    }
    
    strncpy(username_buf, input, MAX_USERNAME - 1);
    username_buf[MAX_USERNAME - 1] = '\0';  /* Guarantee null termination */
    
    return validate_user(username_buf);
}
```

Key elements:
1. **Null check** on input
2. **Length validation** before copy — reject if too long (>= MAX_USERNAME accounts for null terminator)
3. **Bounded copy** with `MAX_USERNAME - 1` to leave room for null terminator
4. **Explicit null termination** at the last valid index
5. **Return an error code** consistent with the function's existing error handling pattern

## Alternative (C++)

If the project uses C++, prefer `std::string`:
```cpp
int process_login(const std::string& input) {
    if (input.size() >= MAX_USERNAME) {
        return AUTH_ERR_INVALID_INPUT;
    }
    return validate_user(input.c_str());
}
```

## Regression Test

```c
void test_login_buffer_overflow(void) {
    /* Normal input */
    assert(process_login("admin") != AUTH_ERR_INVALID_INPUT);
    
    /* Exactly at boundary (63 chars + null) */
    char boundary[MAX_USERNAME];
    memset(boundary, 'A', MAX_USERNAME - 1);
    boundary[MAX_USERNAME - 1] = '\0';
    assert(process_login(boundary) != AUTH_ERR_INVALID_INPUT);
    
    /* Over boundary */
    char overflow[MAX_USERNAME + 10];
    memset(overflow, 'A', sizeof(overflow) - 1);
    overflow[sizeof(overflow) - 1] = '\0';
    assert(process_login(overflow) == AUTH_ERR_INVALID_INPUT);
    
    /* NULL input */
    assert(process_login(NULL) == AUTH_ERR_INVALID_INPUT);
}
```
