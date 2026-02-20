# AI Notes App — Architecture & Implementation Plan

## Vision

A chat-first iOS notes app where you just talk or type naturally. AI handles everything else — organizing notes into the right buckets, extracting dates and reminders, and periodically checking in to keep your notes relevant. It should feel like texting a brilliant personal assistant who never forgets anything.

---

## 1. Core Features

### 1.1 Chat Interface (Primary Input)
- iMessage-style chat UI as the main interaction surface
- Text input with a compose bar at the bottom
- Voice input via iOS Speech framework (tap-and-hold mic button)
- Each message you send becomes a note — AI responds with a confirmation bubble showing where it was filed, any extracted dates, etc.
- Ability to ask the AI questions about your notes ("What did I say about the dentist?", "Show me my work ideas")

### 1.2 Onboarding Flow
- 3-4 screen conversational onboarding (not forms)
- Collects context the LLM uses for smart bucketing:
  - What do you do for work? (role, projects, company)
  - What are your main personal priorities? (health, family, hobbies, finance)
  - Any recurring categories you want? (e.g., "Recipe Ideas", "Book List")
  - Preferred reminder style (gentle nudge vs. aggressive)
- Stored locally as a "context profile" sent with each LLM call
- Can be updated anytime from settings

### 1.3 Smart Bucketing (LLM-Powered)
- Every note is sent to the LLM along with the user's context profile and existing categories
- LLM returns structured JSON:
  - `category` — which bucket (existing or suggests new)
  - `title` — short summarized title
  - `extractedDate` — any date/time mentioned (ISO 8601)
  - `priority` — low / medium / high / urgent
  - `actionItems` — any todos extracted
  - `tags` — relevant keywords
- Categories are auto-created when the LLM identifies a new pattern
- Default seed categories: Work, Personal, Ideas, Lists, Reminders (user can customize)

### 1.4 Weekly Review
- Scheduled local notification (user picks day/time, default: Sunday 10am)
- Opens a dedicated review flow:
  - AI summarizes each bucket ("You have 4 work notes, 2 are older than 2 weeks")
  - Swipe-through cards for older/completed notes: Keep, Archive, Delete
  - AI proactively suggests: "This seems done — archive it?"
  - Summary at the end: "Reviewed 12 notes, archived 3, deleted 1"
- LLM analyzes note age, completion signals, and context to make suggestions

### 1.5 Reminders & Scheduling
- Dates extracted automatically from natural language ("dentist next Tuesday at 3pm")
- Shows extracted date in the chat confirmation — user can tap to adjust
- iOS UserNotifications for local push reminders
- Calendar view showing notes with dates
- Smart reminders: "You mentioned buying groceries 3 days ago — still need to?"

### 1.6 Note Retrieval & Search
- Natural language search ("what was that restaurant someone recommended?")
- LLM-powered semantic search against all notes
- Filter by category, date range, priority, tags
- Quick-access to recent notes from the chat view

---

## 2. UI/UX Design Direction

### 2.1 Design Inspiration
| App | What to borrow |
|-----|---------------|
| iMessage | Chat bubble layout, compose bar, fluid animations |
| Things 3 | Clean typography, subtle colors, satisfying interactions |
| Linear | Smooth transitions, keyboard-first efficiency, minimalist aesthetic |
| Arc Browser | Bold use of color for categories, spatial organization |
| Notion | Card-based category views, clean hierarchy |
| Apple Notes | Native iOS feel, system integration |

### 2.2 Design Principles
- **Conversational first** — the chat IS the app, everything else is secondary
- **Zero-friction input** — open app → start typing/talking → done
- **Delightful micro-interactions** — haptic feedback on categorization, smooth bubble animations
- **Dark mode native** — designed for dark mode first, light mode as alternative
- **Typography-driven** — SF Pro with clear hierarchy, generous spacing

### 2.3 Screen Map

```
App Launch
├── Onboarding (first launch only)
│   ├── Welcome Screen
│   ├── Context Questions (3-4 conversational screens)
│   └── Category Setup
│
├── Main Tab Bar
│   ├── Chat (default/primary)
│   │   ├── Message bubbles (user + AI responses)
│   │   ├── Compose bar (text + mic + attachment)
│   │   └── Quick-action chips ("Show work notes", "What's due today?")
│   │
│   ├── Buckets
│   │   ├── Category grid/list (color-coded cards)
│   │   ├── Category detail → list of notes
│   │   └── Note detail view (full note + metadata + edit)
│   │
│   ├── Timeline
│   │   ├── Calendar strip at top
│   │   ├── Notes with dates shown chronologically
│   │   └── Upcoming reminders
│   │
│   └── Settings
│       ├── Edit context profile
│       ├── Manage categories
│       ├── Weekly review schedule
│       ├── Notification preferences
│       └── API key / account
│
└── Weekly Review (modal flow)
    ├── Summary overview
    ├── Note-by-note swipe review
    └── Review complete summary
```

### 2.4 Key Interactions
- **Send a note**: Type/speak → bubble appears → AI response bubble slides in with categorization confirmation (with haptic)
- **Quick re-categorize**: Long-press a note → drag to different bucket (or tap to pick)
- **Voice input**: Hold mic button → waveform animation → release → transcription appears → auto-sends
- **Weekly review**: Tinder-style card swipe (left = archive, right = keep, down = delete)
- **Category browsing**: Tap bucket card → expand animation → notes list slides in

---

## 3. Technical Architecture

### 3.1 Project Structure

```
MindBucket/
├── App/
│   ├── MindBucketApp.swift              # App entry point
│   └── AppState.swift                   # Global app state
│
├── Features/
│   ├── Onboarding/
│   │   ├── OnboardingView.swift
│   │   ├── OnboardingViewModel.swift
│   │   └── ContextProfileSetup.swift
│   │
│   ├── Chat/
│   │   ├── ChatView.swift               # Main chat interface
│   │   ├── ChatViewModel.swift
│   │   ├── MessageBubble.swift          # Chat bubble component
│   │   ├── ComposeBar.swift             # Input bar with mic
│   │   └── VoiceInputManager.swift      # Speech-to-text
│   │
│   ├── Buckets/
│   │   ├── BucketsGridView.swift        # Category overview
│   │   ├── BucketDetailView.swift       # Notes in a category
│   │   ├── BucketCardView.swift         # Individual category card
│   │   └── BucketsViewModel.swift
│   │
│   ├── Timeline/
│   │   ├── TimelineView.swift           # Calendar + dated notes
│   │   └── TimelineViewModel.swift
│   │
│   ├── NoteDetail/
│   │   ├── NoteDetailView.swift         # Full note view/edit
│   │   └── NoteDetailViewModel.swift
│   │
│   ├── WeeklyReview/
│   │   ├── ReviewFlowView.swift         # Review modal
│   │   ├── ReviewCardView.swift         # Swipeable review card
│   │   └── ReviewViewModel.swift
│   │
│   └── Settings/
│       ├── SettingsView.swift
│       └── SettingsViewModel.swift
│
├── Core/
│   ├── AI/
│   │   ├── AIService.swift              # Claude API client
│   │   ├── NoteClassifier.swift         # Prompt engineering for bucketing
│   │   ├── NoteSearcher.swift           # Semantic search via LLM
│   │   └── ReviewAnalyzer.swift         # Weekly review AI logic
│   │
│   ├── Data/
│   │   ├── Models/
│   │   │   ├── Note.swift               # Core note model
│   │   │   ├── Category.swift           # Bucket/category model
│   │   │   ├── UserContext.swift         # Onboarding context profile
│   │   │   ├── ChatMessage.swift        # Chat UI message model
│   │   │   └── ReviewSession.swift      # Weekly review record
│   │   │
│   │   ├── Persistence/
│   │   │   ├── DataStore.swift          # SwiftData container setup
│   │   │   └── MigrationPlan.swift      # Schema migrations
│   │   │
│   │   └── Repositories/
│   │       ├── NoteRepository.swift     # Note CRUD operations
│   │       ├── CategoryRepository.swift
│   │       └── ContextRepository.swift
│   │
│   ├── Services/
│   │   ├── NotificationService.swift    # Local push notifications
│   │   ├── SpeechService.swift          # Speech-to-text wrapper
│   │   └── HapticService.swift          # Haptic feedback manager
│   │
│   └── Extensions/
│       ├── Date+Extensions.swift
│       ├── Color+Theme.swift
│       └── View+Animations.swift
│
├── Design/
│   ├── Theme.swift                      # Colors, fonts, spacing tokens
│   ├── Components/
│   │   ├── AnimatedGradient.swift       # Background gradients
│   │   ├── ChipView.swift              # Tag/action chips
│   │   └── SwipeableCard.swift          # Reusable swipe card
│   └── Assets.xcassets/                 # Icons, colors, images
│
└── Resources/
    ├── Prompts/
    │   ├── classify_note.txt            # Note classification prompt
    │   ├── weekly_review.txt            # Review analysis prompt
    │   └── search_notes.txt             # Search query prompt
    └── Info.plist
```

### 3.2 Data Models

```
Note
├── id: UUID
├── rawInput: String              // Original user input
├── title: String                 // AI-generated short title
├── content: String               // Cleaned/formatted content
├── category: Category?           // Assigned bucket
├── tags: [String]
├── priority: Priority            // low, medium, high, urgent
├── reminderDate: Date?           // Extracted or manually set
├── isArchived: Bool
├── isCompleted: Bool
├── actionItems: [String]         // Extracted todos
├── createdAt: Date
├── updatedAt: Date
└── lastReviewedAt: Date?

Category
├── id: UUID
├── name: String
├── icon: String                  // SF Symbol name
├── color: String                 // Hex color
├── sortOrder: Int
├── isDefault: Bool               // System-created vs user-created
└── notes: [Note]

UserContext
├── id: UUID
├── workDescription: String
├── personalPriorities: [String]
├── customCategories: [String]
├── reminderStyle: ReminderStyle
├── reviewDay: Weekday
├── reviewTime: Date
└── updatedAt: Date

ChatMessage
├── id: UUID
├── content: String
├── role: MessageRole             // user, assistant
├── linkedNote: Note?             // The note created from this message
├── timestamp: Date
└── messageType: MessageType      // note, query, system, review
```

### 3.3 AI Integration (Claude API)

**Why Claude**: Strong structured output (JSON mode), excellent at classification tasks, good at maintaining context from the user profile, and the tool-use capability maps well to note operations.

**API Flow for Note Creation:**
```
User Input → App sends to Claude API with:
  - System prompt (classification instructions)
  - User context profile
  - Existing category list
  - The user's raw input

Claude returns structured JSON → App parses and creates Note entity
  → Chat UI shows confirmation bubble
  → Notification scheduled if date extracted
```

**Key Prompts Needed:**
1. **Note Classification** — Takes raw input + context → returns category, title, date, priority, tags, action items
2. **Note Search** — Takes search query + note summaries → returns relevant note IDs ranked by relevance
3. **Weekly Review** — Takes list of notes with metadata → returns keep/archive/delete suggestions with reasoning
4. **Re-categorization** — When user context changes, re-evaluate existing notes

**API Key Management:**
- User enters their own Claude API key during onboarding or settings
- Stored in iOS Keychain (not UserDefaults)
- Option to build a backend proxy later for managed API keys

### 3.4 Persistence Layer
- **SwiftData** (modern, SwiftUI-native, replaces Core Data)
- All notes stored on-device for privacy
- iCloud sync via SwiftData's CloudKit integration (future enhancement)

### 3.5 Key iOS Frameworks
| Framework | Purpose |
|-----------|---------|
| SwiftUI | All UI |
| SwiftData | Local persistence |
| Speech | Voice-to-text input |
| UserNotifications | Reminders and weekly review triggers |
| AVFoundation | Audio session for voice input |

---

## 4. Implementation Phases

### Phase 1: Foundation
- Xcode project setup with SwiftUI + SwiftData
- Data models (Note, Category, UserContext, ChatMessage)
- Theme system (colors, typography, spacing tokens)
- Basic app shell with tab navigation
- Claude API service with structured output parsing

### Phase 2: Onboarding
- Welcome screen with app introduction
- Conversational context-gathering screens
- Context profile storage
- Default category seeding
- API key entry (Keychain storage)

### Phase 3: Chat Interface
- Chat view with message bubbles (user + AI)
- Compose bar with text input
- Send message → Claude API → parse response → create Note → show confirmation bubble
- Auto-scroll, keyboard handling, smooth animations
- Message persistence (chat history)

### Phase 4: Voice Input
- Speech framework integration
- Tap-and-hold mic button with waveform animation
- Real-time transcription preview
- Auto-send on release (with option to edit first)

### Phase 5: Buckets View
- Category grid with color-coded cards showing note counts
- Category detail view (list of notes in that category)
- Note detail view with full content, metadata, edit capability
- Long-press to re-categorize
- Swipe actions (archive, delete, set reminder)

### Phase 6: Timeline & Reminders
- Calendar strip + chronological note list
- Date extraction from note classification
- Local notification scheduling
- Tap notification → opens relevant note
- Overdue/upcoming sections

### Phase 7: Weekly Review
- Notification trigger on scheduled day/time
- Review flow: summary → card-by-card swipe → completion summary
- AI-powered suggestions (archive, keep, follow up)
- Review session history

### Phase 8: Search & Retrieval
- Natural language search via chat ("find my notes about...")
- LLM-powered semantic search
- Filter/sort in buckets view
- Spotlight integration (future)

### Phase 9: Polish
- Micro-interactions and haptic feedback
- Animation refinement (spring animations, matched geometry)
- Empty states with personality
- Error handling and offline graceful degradation
- Dark/light mode refinement
- App icon and launch screen

---

## 5. Open Questions & Decisions Needed

| # | Question | Options | Recommendation |
|---|----------|---------|----------------|
| 1 | **API key model** — should users bring their own Claude API key or should we run a backend proxy? | BYOK (simpler, no backend) vs. Backend proxy (better UX, usage tracking) | Start with BYOK, add backend later |
| 2 | **Offline behavior** — what happens when there's no network? | Queue notes locally and classify when back online vs. basic local-only categorization | Queue + classify on reconnect |
| 3 | **Note editing** — can users edit notes after creation? | Full edit (re-triggers classification) vs. Edit content only (keep category) | Full edit with option to re-classify |
| 4 | **Data sync** — iCloud sync across devices? | SwiftData CloudKit sync vs. local only for v1 | Local only for v1, plan for sync |
| 5 | **App name** — what to call it? | MindBucket, Drift, Nota, Inkwell, Thinker | TBD — your call |
| 6 | **Attachments** — should notes support images/files? | Text-only for v1 vs. images from start | Text-only for v1 |
| 7 | **Multiple conversations** — single chat thread or multiple? | Single continuous thread vs. day-based threads | Single thread with date separators |
