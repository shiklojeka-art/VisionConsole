# System Architecture

## 1. UI Layout
The application uses a single-window "Console" design.

```
+---------------------------------------------------------------+
| [ Webcam ] [ Mock ] [ Fullscreen ] [ Exit ]                   | < Toolbar
+---------------------------------------------------------------+
|                                                               |
|   +-------------------------------------------------------+   |
|   |                                                       |   |
|   |                  VIDEO FEED                           |   |
|   |                                                       |   |
|   |      +-------------------------+                      |   |
|   |      |        ROI BOX          |  <-- Draggable       |   |
|   |      |                         |      Resizable       |   |
|   |      |   [ Truck 0.88 CONF ]   |                      |   |
|   |      |   +-----------------+   |  <-- BBox (YOLO)     |   |
|   |      +-------------------------+                      |   |
|   |                                                       |   |
|   +-------------------------------------------------------+   |
|                                                               |
+---------------------------------------------------------------+
| MODE: YOLO | FPS: 30 | TARGETS: 1 | ROI: ACTIVE               | < Status Bar
+---------------------------------------------------------------+
```

## 2. State Machine (Confirmation Logic)

The system avoids "flickering" detections by using a temporal filter.

```mermaid
stateDiagram-v2
    [*] --> TRACKING : Object Detected
    
    state TRACKING {
        [*] --> Counting
        Counting --> Counting : +1 Frame
        Counting --> Lost : Missed > 1s
    }

    TRACKING --> CONFIRMED : >5 Detections AND >2 Seconds
    
    state CONFIRMED {
        [*] --> WebhookSent
        WebhookSent --> TrackingUpdates
        TrackingUpdates --> Lost : Missed > 1s
    }
    
    CONFIRMED --> ACTION_REQUESTED : n8n Feedback (Future)
    Lost --> [*]
```

## 3. Integration Scheme (n8n)

The flow is unidirectional for the prototype, with potential for bidirectional feedback.

```mermaid
sequenceDiagram
    participant YOLO as Desktop App (YOLO)
    participant SM as State Machine
    participant WH as Webhook Sender
    participant N8N as n8n Workflow
    
    YOLO->>SM: Detection (Frame 1)
    YOLO->>SM: Detection (Frame 2...N)
    
    rect rgb(200, 255, 200)
    Note over SM: Criteria Met (>5 frames, >2s)
    SM->>SM: Status = CONFIRMED
    end
    
    SM->>WH: Event: target_confirmed
    WH->>N8N: POST /webhook/vision
    
    Note right of N8N: 1. Human receives Telegram Msg<br/>2. Human clicks "Escalate"
```
