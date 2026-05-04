# Example: Maven Transitive Dependency Override

## Scenario

Snyk reports CVE-2022-42003 in `jackson-databind:2.13.3`. The finding's `dependency_path` is:
```
["my-app", "spring-boot-starter-web:2.7.5", "spring-boot-starter-json:2.7.5", "jackson-databind:2.13.3"]
```

This is a **transitive dependency** — the project doesn't declare `jackson-databind` directly. It comes in through `spring-boot-starter-web`.

The `fix_version` is `2.13.4.2`.

## Wrong Approach

Adding `jackson-databind` as a direct dependency in `<dependencies>`:
```xml
<!-- DON'T DO THIS — it adds jackson-databind as a direct dep, which may
     conflict with the version Spring Boot manages -->
<dependencies>
  <dependency>
    <groupId>com.fasterxml.jackson.core</groupId>
    <artifactId>jackson-databind</artifactId>
    <version>2.13.4.2</version>
  </dependency>
</dependencies>
```

This can cause version conflicts because Spring Boot's BOM also manages jackson-databind. Both the direct declaration and the BOM's managed version compete.

## Correct Approach

### Single-module project

Override the version in `<dependencyManagement>`:
```xml
<dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>com.fasterxml.jackson.core</groupId>
      <artifactId>jackson-databind</artifactId>
      <version>2.13.4.2</version>
    </dependency>
  </dependencies>
</dependencyManagement>
```

This tells Maven: "wherever jackson-databind is pulled in transitively, use version 2.13.4.2 instead of whatever the transitive dependency requested."

### Spring Boot project (using spring-boot-starter-parent)

Spring Boot manages Jackson versions via a property. The cleanest fix:
```xml
<properties>
  <jackson-bom.version>2.13.4.2</jackson-bom.version>
</properties>
```

This overrides the property defined in `spring-boot-starter-parent`, upgrading ALL Jackson modules consistently (jackson-core, jackson-databind, jackson-annotations, etc.).

**How to find the right property name:** Look at the Spring Boot parent POM's `<properties>` section for the property that controls the library version. For Jackson it's `jackson-bom.version`. For other libraries, check the [Spring Boot dependency versions appendix](no-internet-so-check-parent-pom-directly).

Since there's no internet access, check the parent POM directly:
```bash
find ~/.m2/repository/org/springframework/boot/spring-boot-dependencies -name "*.pom" | head -1 | xargs grep -i "jackson"
```

### Multi-module project

The override goes in the **parent POM** (the one with `<modules>`), NOT in individual module POMs:

```
my-project/
├── pom.xml              ← PUT THE OVERRIDE HERE
├── module-a/
│   └── pom.xml
├── module-b/
│   └── pom.xml
└── module-c/
    └── pom.xml
```

Parent `pom.xml`:
```xml
<project>
  <groupId>com.example</groupId>
  <artifactId>my-project-parent</artifactId>
  <packaging>pom</packaging>

  <dependencyManagement>
    <dependencies>
      <dependency>
        <groupId>com.fasterxml.jackson.core</groupId>
        <artifactId>jackson-databind</artifactId>
        <version>2.13.4.2</version>
      </dependency>
    </dependencies>
  </dependencyManagement>

  <modules>
    <module>module-a</module>
    <module>module-b</module>
    <module>module-c</module>
  </modules>
</project>
```

All child modules inherit this override and will use 2.13.4.2 for jackson-databind.

## Verification

After making the change:
```bash
mvn dependency:tree -Dincludes=com.fasterxml.jackson.core:jackson-databind
```

Expected output should show `2.13.4.2` everywhere, with no `2.13.3` remaining:
```
[INFO] --- dependency:3.3.0:tree (default-cli) @ my-project ---
[INFO] com.example:my-project:jar:1.0.0
[INFO] \- org.springframework.boot:spring-boot-starter-web:jar:2.7.5:compile
[INFO]    \- org.springframework.boot:spring-boot-starter-json:jar:2.7.5:compile
[INFO]       \- com.fasterxml.jackson.core:jackson-databind:jar:2.13.4.2:compile
```
