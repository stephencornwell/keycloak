# Mapping DAST Endpoints to Source Code Handlers

A Bright DAST finding gives you an HTTP endpoint (e.g., `POST /api/v2/users/:id/profile`). You need to find the source code that handles this request. This guide covers the most common web frameworks.

## Express.js / Node.js

**Route registration patterns:**
```javascript
// Direct registration
app.post('/api/v2/users/:id/profile', handleUserProfile);

// Router-based (more common in larger apps)
const router = express.Router();
router.post('/users/:id/profile', handleUserProfile);
app.use('/api/v2', router);
```

**Search strategy:**
1. Search for the URL path: `grep -r "users.*profile" --include="*.{js,ts}"`
2. Search for router files: `find . -name "*route*" -o -name "*router*"`
3. Check the main app file (typically `app.js`, `server.js`, `index.js`) for `app.use()` calls to find how routers are mounted
4. Follow the route prefix chain: `/api/v2` (app.use) + `/users/:id/profile` (router.post)

**Middleware chain:**
```javascript
app.use('/api', authMiddleware);         // runs first
app.use('/api', validationMiddleware);   // runs second
router.post('/users/:id/profile', handler); // runs last
```
The vulnerability might be in any layer. Check middleware too.

## Spring Boot (Java)

**Route registration patterns:**
```java
@RestController
@RequestMapping("/api/v2")
public class UserController {
    
    @PostMapping("/users/{id}/profile")
    public ResponseEntity<?> updateProfile(@PathVariable Long id, @RequestBody ProfileDTO body) {
        // handler code
    }
}
```

**Search strategy:**
1. Search for the URL path: `grep -r "users.*profile" --include="*.java"`
2. Search for controller annotations: `grep -r "@RequestMapping\|@PostMapping\|@GetMapping" --include="*.java"`
3. Note: `@RequestMapping` on the class sets the prefix, method-level annotations add the suffix
4. Check for `WebMvcConfigurer` or `SecurityFilterChain` for interceptors/filters

**Spring Security filters:**
```java
@Bean
public SecurityFilterChain filterChain(HttpSecurity http) {
    http.authorizeHttpRequests(auth -> auth
        .requestMatchers("/api/v2/users/**").authenticated()
    );
}
```
Vulnerabilities in filter/interceptor logic affect all matching endpoints.

## ASP.NET / C#

**Route registration patterns:**
```csharp
[ApiController]
[Route("api/v2/[controller]")]
public class UsersController : ControllerBase
{
    [HttpPost("{id}/profile")]
    public IActionResult UpdateProfile(int id, [FromBody] ProfileDto body)
    {
        // handler code
    }
}
```

**Search strategy:**
1. Search for the URL path: `grep -r "users.*profile" --include="*.cs"`
2. Search for controller attributes: `grep -r "\[HttpPost\]\|\[Route\]\|\[ApiController\]" --include="*.cs"`
3. The `[controller]` token in `[Route]` is replaced by the class name minus "Controller" (UsersController → "Users")
4. Check `Startup.cs` / `Program.cs` for middleware registration

**Middleware:**
```csharp
app.UseAuthentication();
app.UseAuthorization();
app.UseMiddleware<RequestValidationMiddleware>();
```
Middleware runs in order. Check each one for the endpoint's path.

## Flask / Django (Python)

**Flask:**
```python
@app.route('/api/v2/users/<int:id>/profile', methods=['POST'])
def update_profile(id):
    # handler code

# Or with blueprints
bp = Blueprint('users', __name__, url_prefix='/api/v2')

@bp.route('/users/<int:id>/profile', methods=['POST'])
def update_profile(id):
    # handler code
```

**Django:**
```python
# urls.py
urlpatterns = [
    path('api/v2/users/<int:id>/profile/', views.UpdateProfileView.as_view()),
]

# views.py
class UpdateProfileView(APIView):  # DRF
    def post(self, request, id):
        # handler code
```

**Search strategy:**
1. Flask: `grep -r "route.*users" --include="*.py"` or search for `url_prefix`
2. Django: search `urls.py` files for the path pattern: `grep -r "users.*profile" --include="*.py"`
3. Check for decorators: `@login_required`, `@permission_required`, custom decorators

## General Tips

1. **URL parameters may be named differently** in the code vs. the Bright finding. Bright shows `:id`, the framework may use `{id}`, `<id>`, `<int:id>`, etc.

2. **Check for URL rewriting** — a reverse proxy (nginx, Apache) may rewrite URLs before they reach the application. Look for nginx configs or a `proxy.conf`.

3. **API versioning** may be handled at the reverse proxy level, not in application code. If you can't find `/api/v2/` in the code, check for `/v2/` or just `/users/`.

4. **GraphQL endpoints** are different — all requests go to one URL (e.g., `/graphql`). The actual handler depends on the query/mutation name, not the URL path. Search for resolver functions matching the operation name from the Bright finding.

5. **Gateway/BFF patterns:** In microservice architectures, the endpoint Bright found may be on an API gateway that proxies to a backend service. Check if the repo is the gateway or the backend service.
