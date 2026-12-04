# ER-диаграмма

```mermaid
erDiagram
    USER ||--o| MENTOR_PROFILE : has
    USER ||--o{ ENROLLMENT : makes
    USER ||--o{ REVIEW : writes
    USER ||--o{ NOTIFICATION : receives
    MENTOR_PROFILE ||--o{ WORKSHOP : conducts
    WORKSHOP ||--o{ ENROLLMENT : receives
    WORKSHOP ||--o{ REVIEW : gets
    WORKSHOP ||--o{ NOTIFICATION : concerns
    SKILL }o--o{ WORKSHOP : tags
    SKILL }o--o{ MENTOR_PROFILE : known_by

    USER {
        int id PK
        string name
        string email UK
        string password_hash
    }
    MENTOR_PROFILE {
        int user_id PK
        text experience
        string format "online/offline/both"
        int price "0 = free"
    }
    SKILL {
        int id PK
        string name UK
    }
    WORKSHOP {
        int id PK
        int mentor_id FK
        string title
        text description
        text program
        text requirements
        datetime starts_at
        int duration_min
        int max_participants
        string format
        int price
    }
    ENROLLMENT {
        int id PK
        int workshop_id FK
        int user_id FK
        string status "confirmed, waitlist, cancelled, attended"
        datetime created_at
    }
    REVIEW {
        int id PK
        int workshop_id FK
        int user_id FK
        int rating "1-5"
        text text
        datetime created_at
    }
    NOTIFICATION {
        int id PK
        int user_id FK
        int workshop_id FK
        string kind "reminder, promoted"
        string text
        datetime created_at
        bool is_read
    }
```

Уникальные пары: ENROLLMENT (workshop_id, user_id), REVIEW (workshop_id, user_id), NOTIFICATION (user_id, workshop_id, kind).
Связи многие-ко-многим хранятся в таблицах workshop_skills и mentor_skills.