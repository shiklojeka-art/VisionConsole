import time

class TrackedTarget:
    def __init__(self, target_id, label, bbox, confidence):
        self.id = target_id
        self.label = label
        self.bbox = bbox  # [x, y, w, h]
        self.confidence = confidence
        self.first_seen = time.time()
        self.last_seen = time.time()
        self.detection_count = 1
        self.status = "TRACKING"  # TRACKING, CONFIRMED, ACTION_REQUESTED
        self.history = []  # Store centroids for path
        self.notified = False # To prevent spamming webhooks

    def update(self, bbox, confidence):
        self.last_seen = time.time()
        self.bbox = bbox
        self.confidence = confidence
        self.detection_count += 1
        self.history.append(self.get_centroid())

    def get_centroid(self):
        return (self.bbox[0] + self.bbox[2] / 2, self.bbox[1] + self.bbox[3] / 2)

class StateMachine:
    def __init__(self):
        self.targets = {}
        self.next_id = 1
    
    def update(self, detections, dt):
        """
        Returns list of events: [{'type': 'confirmed', 'target': target_obj}]
        """
        current_ids = []
        events = []
        
        # Simple IoU matching (greedy)
        for det in detections:
            matched_id = None
            best_iou = 0.0
            
            for t_id, target in self.targets.items():
                iou = self.calculate_iou(target.bbox, det['bbox'])
                if iou > 0.3 and iou > best_iou:  # 0.3 IOU threshold
                    best_iou = iou
                    matched_id = t_id
            
            if matched_id:
                self.targets[matched_id].update(det['bbox'], det['conf'])
                current_ids.append(matched_id)
            else:
                new_id = self.next_id
                self.next_id += 1
                self.targets[new_id] = TrackedTarget(new_id, det['label'], det['bbox'], det['conf'])
                current_ids.append(new_id)

        # Logic: Check for confirmation
        for t_id in current_ids:
            target = self.targets[t_id]
            time_alive = target.last_seen - target.first_seen
            
            if target.status == "TRACKING":
                # Condition: > 5 detections AND > 2 seconds alive
                if target.detection_count >= 5 and time_alive >= 2.0:
                    target.status = "CONFIRMED"
                    if not target.notified:
                        target.notified = True
                        events.append({'type': 'confirmed', 'target': target})
        
        # Cleanup old targets
        cleanup_ids = []
        now = time.time()
        for t_id, target in self.targets.items():
            if now - target.last_seen > 1.0: # Lost for 1 sec
                cleanup_ids.append(t_id)
        
        for t_id in cleanup_ids:
            del self.targets[t_id]

        return self.targets, events

    def calculate_iou(self, boxA, boxB):
        # box: x, y, w, h
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[0] + boxA[2], boxB[0] + boxB[2])
        yB = min(boxA[1] + boxA[3], boxB[1] + boxB[3])

        interArea = max(0, xB - xA) * max(0, yB - yA)
        boxAArea = boxA[2] * boxA[3]
        boxBArea = boxB[2] * boxB[3]
        
        iou = interArea / float(boxAArea + boxBArea - interArea)
        return iou
