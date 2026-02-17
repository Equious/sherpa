# Frontend Architecture

## Design Philosophy: Refined Analytical Workspace

A sophisticated data analysis interface that combines professional analytics with conversational AI guidance.

### Visual Identity

**Color Palette:**
- Deep navy/charcoal backgrounds (#0f1117, #1a1d29)
- Warm amber accents (#f59e0b) for primary actions
- Cool blue highlights (#3b82f6) for data and AI elements
- Soft greens for positive indicators (#10b981)

**Typography:**
- **Display**: Crimson Pro (sophisticated serif for headings)
- **Body**: DM Sans (clean, readable sans-serif)
- **Data/Code**: JetBrains Mono (technical precision)

**Motion & Interaction:**
- Smooth Framer Motion animations for state transitions
- Staggered reveals on data loading
- Hover states that provide feedback
- Loading indicators with personality

## Component Architecture

```
App (Main Container)
├── InitializeScreen (Entry point)
│   ├── Dataset selection (Test vs Full)
│   ├── Error handling
│   └── Feature highlights
│
└── Main Application
    ├── Header
    │   ├── Title with gradient
    │   └── Session ID badge
    │
    ├── Chat Interface (Left Column)
    │   ├── Message history with animations
    │   ├── User/Assistant messages
    │   ├── Reasoning details (collapsible)
    │   ├── Applied filters display
    │   └── Input form with submit
    │
    └── Sidebar (Right Column)
        ├── Data Funnel
        │   ├── Visual funnel diagram
        │   ├── Initial → Current progression
        │   ├── Animated bars
        │   └── Reduction metrics
        │
        └── Stats Panel
            ├── Score distributions chart
            ├── Score details grid
            └── Top applications cards
```

## Key Features

### 1. Chat Interface (`ChatInterface.tsx`)
- Conversational AI that asks strategic filtering questions
- Real-time message streaming with animations
- Collapsible reasoning sections (transparency)
- Filter chips showing what was applied
- Smart textarea with keyboard shortcuts

### 2. Data Funnel (`DataFunnel.tsx`)
- Visual representation of data reduction
- Animated progress bars with shimmer effects
- Shows: Initial count → Filters applied → Current count
- Reduction percentage and metrics
- Updates in real-time as filters are applied

### 3. Stats Panel (`StatsPanel.tsx`)
- Interactive bar chart (Recharts) for score distributions
- Score detail cards with min/max/avg
- Top application previews
- Responsive design for different screen sizes

### 4. Initialize Screen (`InitializeScreen.tsx`)
- Dataset selection (Test 50 / Full 2,041)
- Clear cost and time expectations
- Feature highlights with icons
- Smooth loading states

## State Management

### useConversation Hook (`hooks/useConversation.ts`)

Manages all conversation state:
- `conversationId` - Current session
- `messages` - Chat history with metadata
- `stats` - Current dataset statistics
- `isLoading` - Loading state
- `error` - Error messages
- `goalReached` - Whether filtering is complete

Functions:
- `initialize()` - Start new conversation
- `sendMessage()` - Send user response and get next question

## API Integration (`api/client.ts`)

Clean API client with typed responses:
- `initializeConversation()` - POST /api/initialize
- `sendChatMessage()` - POST /api/chat
- `getStats()` - GET /api/stats/:id
- `explainDecision()` - POST /api/explain

All API calls go through Vite proxy to avoid CORS issues.

## Design System (`styles/globals.css`)

**CSS Custom Properties:**
```css
--bg-primary: #0f1117     /* Main background */
--bg-secondary: #1a1d29   /* Cards, panels */
--bg-tertiary: #242837    /* Nested elements */
--accent-amber: #f59e0b   /* Primary actions */
--accent-blue: #3b82f6    /* Data, AI elements */
```

**Reusable Classes:**
- `.card` - Standard card with hover effect
- `.badge` - Status badges (color variants)
- `.text-gradient` - Amber→Blue gradient text
- `.glass-effect` - Frosted glass backdrop
- `.mono` - Monospace font utility

**Animations:**
- `fadeIn` - Gentle entrance
- `slideInRight` - Directional entrance
- `pulse` - Loading indicator
- `shimmer` - Data loading effect

## Responsive Design

**Breakpoints:**
- Desktop (>1400px): 3-column layout, full sidebar
- Tablet (1200-1400px): Narrower sidebar
- Mobile (<1200px): Stacked layout, horizontal sidebar
- Small mobile (<768px): Single column, simplified header

## Technical Stack

- **React 18** - UI framework with hooks
- **TypeScript** - Full type safety
- **Vite** - Fast dev server and builds
- **Framer Motion** - Smooth animations
- **Recharts** - Data visualization
- **CSS Custom Properties** - Theming system

## File Structure

```
frontend/
├── index.html              # Entry HTML
├── package.json            # Dependencies
├── tsconfig.json           # TypeScript config
├── vite.config.ts          # Vite configuration
├── start.sh                # Quick start script
│
└── src/
    ├── main.tsx            # React entry point
    ├── App.tsx             # Main application
    ├── App.css             # App-level styles
    │
    ├── api/
    │   └── client.ts       # API integration
    │
    ├── components/
    │   ├── InitializeScreen.tsx/css
    │   ├── ChatInterface.tsx/css
    │   ├── DataFunnel.tsx/css
    │   └── StatsPanel.tsx/css
    │
    ├── hooks/
    │   └── useConversation.ts
    │
    ├── lib/
    │   └── types.ts        # TypeScript types
    │
    └── styles/
        └── globals.css     # Design system
```

## Development Workflow

1. **Start dev server**: `./start.sh` or `npm run dev`
2. **Hot reload**: Vite provides instant updates
3. **Type checking**: TypeScript catches errors
4. **API proxy**: Vite proxies `/api/*` to localhost:8000
5. **Build**: `npm run build` for production

## Future Enhancements

Potential additions:
- Decision tree visualization (React Flow)
- Conversation forking/branching
- Export filtered results
- Dark/light theme toggle
- Keyboard shortcuts panel
- Application detail modal
- Undo/redo filters
- Save/load conversations

## Performance Considerations

- **Code splitting**: Lazy load heavy components
- **Memoization**: React.memo for expensive renders
- **Virtual scrolling**: For large application lists
- **API caching**: Stats cached in hook state
- **Optimized animations**: CSS-first, GPU-accelerated

## Accessibility

- Semantic HTML structure
- ARIA labels on interactive elements
- Keyboard navigation support
- High contrast ratios (WCAG AA)
- Focus indicators on all controls
- Screen reader friendly alt text
