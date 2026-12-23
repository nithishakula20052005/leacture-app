from __future__ import annotations

from .database import db
from .models import (
    Chunk,
    Citation,
    FormulaTermBreakdown,
    Lecture,
    LectureNotes,
    MiniQuiz,
    NoteChecklistItem,
    NoteFormula,
    NoteTopic,
    PresentationSlide,
    QuizQuestion,
    RecommendedVideo,
    SlidePage,
    TranscriptSegment,
)


def _cs229_lecture() -> Lecture:
    lec_id = "lec-cs229-backprop"
    transcript = [
        TranscriptSegment(
            id="t-cs229-1",
            start_time=0,
            end_time=120,
            speaker="Prof. Andrew Ng",
            text="Welcome to CS 229. Today we explore deep neural networks, how layered representations learn features automatically, and why training deep architectures efficiently requires backpropagation.",
        ),
        TranscriptSegment(
            id="t-cs229-2",
            start_time=120,
            end_time=280,
            speaker="Prof. Andrew Ng",
            text="At 03:00 we define loss functions: Mean Squared Error (MSE) is used for continuous regression problems, while Cross-Entropy loss paired with Softmax measures divergence between true labels and predicted probabilities for multi-class classification.",
        ),
        TranscriptSegment(
            id="t-cs229-3",
            start_time=280,
            end_time=520,
            speaker="Prof. Andrew Ng",
            text="During the forward pass, each layer computes a linear combination z[l] = W[l] a[l-1] + b[l], followed by a non-linear activation a[l] = g(z[l]) such as Sigmoid, Tanh, or ReLU. Without non-linearities, stacking layers collapses to a single linear model.",
        ),
        TranscriptSegment(
            id="t-cs229-4",
            start_time=520,
            end_time=690,
            speaker="Prof. Andrew Ng",
            text="Now at 08:42 we formally derive the backpropagation algorithm on the computational graph. Using reverse-mode dynamic programming and the chain rule, dL/dW[l] = (dL/da[l]) * (da[l]/dz[l]) * (dz[l]/dW[l]). At 09:40, dz/dW simplifies to previous activation a[l-1]. By caching delta = dL/dz, all network gradients are computed in linear O(N) time at 10:50.",
        ),
        TranscriptSegment(
            id="t-cs229-5",
            start_time=690,
            end_time=840,
            speaker="Prof. Andrew Ng",
            text="Gradient descent then updates every weight via W := W - alpha * dL/dW. Choosing the learning rate alpha carefully balances convergence speed against oscillation or divergence.",
        ),
        TranscriptSegment(
            id="t-cs229-6",
            start_time=840,
            end_time=1020,
            speaker="Prof. Andrew Ng",
            text="At 14:10 we examine the vanishing gradient problem. Sigmoid derivative g'(z) = g(z)(1-g(z)) has a maximum value of 0.25 at z=0. Multiplying factors <= 0.25 across many layers causes gradients in early layers to shrink exponentially to zero (14:50). At 15:40 we switch to ReLU whose derivative is strictly 1.0 for z > 0, keeping gradient flow healthy in deep networks.",
        ),
    ]

    chunks = [
        Chunk(
            id="ch-cs229-1",
            lecture_id=lec_id,
            source_type="audio",
            location_type="timestamp",
            start_time=0,
            end_time=120,
            text=transcript[0].text,
            tokens=38,
        ),
        Chunk(
            id="ch-cs229-2",
            lecture_id=lec_id,
            source_type="audio",
            location_type="timestamp",
            start_time=180,
            end_time=280,
            text=transcript[1].text,
            tokens=48,
        ),
        Chunk(
            id="ch-cs229-3",
            lecture_id=lec_id,
            source_type="audio",
            location_type="timestamp",
            start_time=310,
            end_time=520,
            text=transcript[2].text,
            tokens=52,
        ),
        Chunk(
            id="ch-cs229-4",
            lecture_id=lec_id,
            source_type="audio",
            location_type="timestamp",
            start_time=522,
            end_time=690,
            text=transcript[3].text,
            tokens=76,
        ),
        Chunk(
            id="ch-cs229-5",
            lecture_id=lec_id,
            source_type="audio",
            location_type="timestamp",
            start_time=690,
            end_time=840,
            text=transcript[4].text,
            tokens=34,
        ),
        Chunk(
            id="ch-cs229-6",
            lecture_id=lec_id,
            source_type="audio",
            location_type="timestamp",
            start_time=850,
            end_time=1020,
            text=transcript[5].text,
            tokens=74,
        ),
    ]

    notes = LectureNotes(
        overview="An intuitive and mathematical walkthrough of **deep neural networks, loss functions, backpropagation via the chain rule, and vanishing gradients**—with every concept anchored to exact lecture timestamps.",
        key_takeaways=[
            "Non-linear activations are essential so stacked layers represent complex functions.",
            "Backpropagation caches intermediate deltas to compute every gradient in O(N) time.",
            "Sigmoid saturates with max derivative 0.25, causing vanishing gradients in deep nets.",
            "ReLU maintains slope 1.0 for z > 0, enabling stable deep gradient propagation.",
        ],
        topics=[
            NoteTopic(
                id="cs229-top-1",
                title="Loss Functions: MSE vs. Cross-Entropy",
                tag="Optimization",
                read_time="2 min read",
                citation=Citation(type="timestamp", value=180, label="03:00", snippet="Loss formulation for regression and classification"),
                summary="Loss functions quantify how far model predictions are from ground truth targets and drive parameter updates.",
                bullets=[
                    "Mean Squared Error (MSE) penalizes squared residuals for continuous regression.",
                    "Cross-Entropy paired with Softmax measures class probability divergence.",
                    "Lower loss corresponds directly to better fit on training examples.",
                ],
                eli5_explanation="Think of the loss function like a golf scorecard—it tells the model how many strokes away it is from sinking the ball in the hole.",
                mini_quiz=MiniQuiz(
                    question="Which loss function pairs naturally with Softmax for multi-class classification?",
                    options=["Mean Squared Error", "Cross-Entropy Loss", "Manhattan Distance"],
                    answer=1,
                    explanation="Cross-Entropy measures the gap between the predicted probability distribution and the true one-hot class label.",
                ),
            ),
            NoteTopic(
                id="cs229-top-2",
                title="Backpropagation & Reverse-Mode Chain Rule",
                tag="Core Algorithm",
                read_time="4 min read",
                citation=Citation(type="timestamp", value=522, label="08:42", snippet="Formal derivation of backprop on the computational graph"),
                summary="Backpropagation applies the chain rule from output loss backward through each layer while caching intermediate deltas.",
                bullets=[
                    "Decomposes dL/dW[l] into three reusable local derivatives.",
                    "Reuses previous layer activation a[l-1] when computing weight gradients (09:40).",
                    "Avoids redundant work—computes all gradients in O(N) linear time (10:50).",
                ],
                eli5_explanation="Imagine passing a teacher's grading note back down a relay team: each runner checks how much their handoff affected the final time and adjusts just a bit for the next race.",
                mini_quiz=MiniQuiz(
                    question="Why does caching intermediate delta = dL/dz make backpropagation fast?",
                    options=[
                        "It skips the forward pass completely",
                        "It reduces gradient computation to O(N) linear time",
                        "It removes the need for activation functions",
                    ],
                    answer=1,
                    explanation="Caching avoids exponentially re-computing overlapping derivative paths across layers.",
                ),
            ),
            NoteTopic(
                id="cs229-top-3",
                title="Vanishing Gradients & Why ReLU Wins",
                tag="Deep Networks",
                read_time="3 min read",
                citation=Citation(type="timestamp", value=850, label="14:10", snippet="Sigmoid derivative peaks at 0.25 causing decay"),
                summary="Early layers stop learning when repeatedly multiplying small activation derivatives shrinks the gradient toward zero.",
                bullets=[
                    "Sigmoid derivative g'(z) = g(z)(1-g(z)) is bounded by 0.25 at z=0 (14:50).",
                    "Multiplying ten factors of 0.25 shrinks the signal below 0.000001.",
                    "ReLU has derivative 1.0 for z > 0, keeping deep gradients healthy (15:40).",
                ],
                eli5_explanation="Picture playing the telephone game across 20 people who whisper quieter each time—by person #1 the message vanishes. ReLU keeps everyone speaking at full volume.",
                mini_quiz=MiniQuiz(
                    question="What is the maximum value of the Sigmoid derivative g'(z)?",
                    options=["1.0", "0.5", "0.25"],
                    answer=2,
                    explanation="At z=0, g(0)=0.5 so g'(0) = 0.5 * (1 - 0.5) = 0.25.",
                ),
            ),
        ],
        formulas=[
            NoteFormula(
                name="Backpropagation Weight Gradient",
                formula="dL/dW[l] = (dL/da[l]) * (da[l]/dz[l]) * a[l-1]",
                explanation="Chain rule factorization linking scalar loss L to layer l weight matrix W[l].",
                citation=Citation(type="timestamp", value=522, label="08:42"),
                breakdown=[
                    FormulaTermBreakdown(term="dL/da[l]", meaning="Upstream error sensitivity arriving from layer l+1"),
                    FormulaTermBreakdown(term="da[l]/dz[l]", meaning="Local derivative of activation function g'(z[l])"),
                    FormulaTermBreakdown(term="a[l-1]", meaning="Cached activation output from previous layer"),
                ],
            ),
            NoteFormula(
                name="Sigmoid Derivative",
                formula="g'(z) = g(z) * (1 - g(z)) <= 0.25",
                explanation="Explains why deep Sigmoid networks suffer from exponentially shrinking early-layer gradients.",
                citation=Citation(type="timestamp", value=890, label="14:50"),
                breakdown=[
                    FormulaTermBreakdown(term="g(z)", meaning="Sigmoid output in range (0, 1)"),
                    FormulaTermBreakdown(term="<= 0.25", meaning="Strict upper bound achieved at z = 0"),
                ],
            ),
        ],
        checklist=[
            NoteChecklistItem(id="chk-229-1", text="Compare MSE vs Cross-Entropy loss use cases", done=True, citation=Citation(type="timestamp", value=180, label="03:00")),
            NoteChecklistItem(id="chk-229-2", text="Trace the chain rule for a 2-layer network by hand", done=False, citation=Citation(type="timestamp", value=522, label="08:42")),
            NoteChecklistItem(id="chk-229-3", text="Explain why ReLU solves Sigmoid vanishing gradients", done=False, citation=Citation(type="timestamp", value=940, label="15:40")),
        ],
    )

    slides = [
        PresentationSlide(
            id="ps-229-1",
            slide_number=1,
            title="Deep Learning & Backpropagation",
            subtitle="CS 229 • Prof. Andrew Ng • Lecture Summary Deck",
            bullets=[
                "Forward pass & non-linear activation functions",
                "Loss formulations: MSE vs. Cross-Entropy",
                "O(N) Backpropagation via reverse-mode chain rule",
                "Solving vanishing gradients with ReLU",
            ],
            key_takeaway="Backpropagation turns deep network training into a tractable O(N) algorithm.",
            timestamp_ref="00:00",
            citation=Citation(type="timestamp", value=0, label="00:00"),
            speaker_notes="Welcome learners and outline how forward pass, loss, and backward gradients connect.",
            layout="title",
        ),
        PresentationSlide(
            id="ps-229-2",
            slide_number=2,
            title="Loss Functions Guide Learning",
            subtitle="Regression vs. Multi-Class Classification",
            bullets=[
                "MSE measures squared prediction errors for continuous targets",
                "Softmax converts raw logits into calibrated probabilities",
                "Cross-Entropy penalizes confident wrong predictions strongly",
            ],
            key_takeaway="Pick the loss function that matches your output variable type.",
            timestamp_ref="03:00",
            citation=Citation(type="timestamp", value=180, label="03:00"),
            speaker_notes="Contrast continuous regression outputs against categorical class probabilities.",
            layout="standard",
        ),
        PresentationSlide(
            id="ps-229-3",
            slide_number=3,
            title="Backpropagation Chain Rule",
            subtitle="Dynamic Programming on Computational Graphs",
            bullets=[
                "Compute upstream delta = dL/dz starting at the loss node",
                "Reuse cached activation a[l-1] for weight gradient dL/dW[l]",
                "One backward pass computes every parameter gradient in O(N)",
            ],
            key_takeaway="Caching intermediate partials prevents exponential recomputation.",
            timestamp_ref="08:42",
            citation=Citation(type="timestamp", value=522, label="08:42"),
            speaker_notes="Walk step-by-step through the chain rule product on the slide.",
            layout="standard",
        ),
        PresentationSlide(
            id="ps-229-4",
            slide_number=4,
            title="Vanishing Gradients & ReLU",
            subtitle="Why Activation Choice Matters in Deep Nets",
            bullets=[
                "Sigmoid derivative peaks at 0.25 and approaches 0 at extremes",
                "Repeated multiplication decays early-layer updates exponentially",
                "ReLU slope is strictly 1.0 for z > 0 — preserves gradient flow",
            ],
            key_takeaway="Switch hidden layers from Sigmoid to ReLU to keep deep layers trainable.",
            timestamp_ref="14:10",
            citation=Citation(type="timestamp", value=850, label="14:10"),
            speaker_notes="Show numerically how 0.25^10 shrinks to less than 1e-6.",
            layout="highlight",
        ),
    ]

    quiz = [
        QuizQuestion(
            id="qz-229-1",
            question="At what timestamp does Prof. Andrew Ng formally derive backpropagation?",
            options=["03:00", "08:42", "14:10", "16:30"],
            correct_answer=1,
            explanation="Backpropagation is formally introduced on the computational graph at 08:42.",
            citation=Citation(type="timestamp", value=522, label="08:42"),
        ),
        QuizQuestion(
            id="qz-229-2",
            question="What time complexity does backpropagation achieve for computing all network gradients?",
            options=["O(2^N) exponential", "O(N^3) cubic", "O(N) linear", "O(1) constant"],
            correct_answer=2,
            explanation="By caching intermediate deltas in reverse order, all gradients are computed in O(N) time (10:50).",
            citation=Citation(type="timestamp", value=650, label="10:50"),
        ),
        QuizQuestion(
            id="qz-229-3",
            question="Why does ReLU outperform Sigmoid in hidden layers of deep neural networks?",
            options=[
                "Its derivative is 1.0 for z > 0, avoiding vanishing gradients",
                "It outputs probabilities strictly between 0 and 1",
                "It eliminates the need for a loss function",
                "It forces all weights to remain identical",
            ],
            correct_answer=0,
            explanation="Unlike Sigmoid (max derivative 0.25), ReLU maintains unit gradient for positive inputs (15:40).",
            citation=Citation(type="timestamp", value=940, label="15:40"),
        ),
        QuizQuestion(
            id="qz-229-4",
            question="Which loss function is best paired with Softmax for multi-class classification?",
            options=["Mean Squared Error", "Cross-Entropy Loss", "Hinge Regression", "Euclidean Norm"],
            correct_answer=1,
            explanation="Cross-Entropy measures probability divergence directly between true labels and Softmax outputs (03:00).",
            citation=Citation(type="timestamp", value=180, label="03:00"),
        ),
    ]

    videos = [
        RecommendedVideo(
            id="vid-229-1",
            title="What is backpropagation really doing?",
            channel="3Blue1Brown",
            url="https://www.youtube.com/watch?v=Ilg3gGewQ5U",
            thumbnail_url="https://images.unsplash.com/photo-1509228468518-180dd4864904?w=600&auto=format&fit=crop&q=80",
            duration="13:54",
            platform="YouTube",
            description="Stunning visual intuition of how gradients nudge weights and biases inside a neural network.",
            topics=["Backpropagation", "Visual Guide", "Intuition"],
            relevance_score=99,
        ),
        RecommendedVideo(
            id="vid-229-2",
            title="Backpropagation calculus",
            channel="3Blue1Brown",
            url="https://www.youtube.com/watch?v=tIeHLnjs5U8",
            thumbnail_url="https://images.unsplash.com/photo-1635070041078-e363dbe005cb?w=600&auto=format&fit=crop&q=80",
            duration="10:17",
            platform="YouTube",
            description="Step-by-step chain rule breakdown connecting directly to the derivation at 08:42.",
            topics=["Chain Rule", "Calculus", "Gradients"],
            relevance_score=97,
        ),
        RecommendedVideo(
            id="vid-229-3",
            title="Neural Networks Part 3: ReLU in Action!",
            channel="StatQuest with Josh Starmer",
            url="https://www.youtube.com/watch?v=68BZ5f7P94E",
            thumbnail_url="https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=600&auto=format&fit=crop&q=80",
            duration="17:42",
            platform="YouTube",
            description="Friendly walkthrough showing how ReLU bends curves and avoids Sigmoid saturation.",
            topics=["ReLU", "Activation", "StatQuest"],
            relevance_score=94,
        ),
        RecommendedVideo(
            id="vid-229-4",
            title="Stanford CS229: Machine Learning Course",
            channel="Stanford Online",
            url="https://www.youtube.com/playlist?list=PLoROMvodv4rMiGQp3WXShtMGgzqpfVfbU",
            thumbnail_url="https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=600&auto=format&fit=crop&q=80",
            duration="Playlist",
            platform="Stanford",
            description="Complete official Stanford CS229 lecture playlist with Andrew Ng.",
            topics=["Stanford", "Full Course", "ML Theory"],
            relevance_score=92,
        ),
    ]

    return Lecture(
        id=lec_id,
        title="Deep Learning & Backpropagation Algorithm",
        course_code="CS 229",
        instructor="Prof. Andrew Ng",
        type="audio",
        duration=1020,
        created_at="2025-01-10T09:00:00",
        file_size="18.4 MB",
        status="ready",
        is_demo=True,
        transcript=transcript,
        chunks=chunks,
        notes=notes,
        presentation_slides=slides,
        recommended_videos=videos,
        quiz=quiz,
    )


def _cs106b_lecture() -> Lecture:
    lec_id = "lec-cs106b-bst"
    slide_pages = [
        SlidePage(
            page_number=1,
            title="Binary Search Trees (BSTs)",
            extracted_text="Stanford CS 106B: Binary Search Trees, Recursive Invariants, Traversals, and Self-Balancing AVL Trees.",
            has_ocr=False,
            thumbnail_color="#1e1b4b",
            bullets=["Ordered hierarchical data structure", "Fast average lookup, insert & delete", "Basis for balanced maps and sets"],
        ),
        SlidePage(
            page_number=3,
            title="Tree Height & Lookup Complexity",
            extracted_text="A balanced binary tree with N nodes has height h = floor(log2(N)). Each comparison halves the remaining search space, giving O(log N) average runtime.",
            has_ocr=False,
            thumbnail_color="#312e81",
            bullets=["Height formula: h = floor(log2(N))", "Each step eliminates ~50% of nodes", "Average lookup complexity: O(log N)"],
        ),
        SlidePage(
            page_number=4,
            title="The Binary Search Tree Invariant",
            extracted_text="For every node X: all values in X's left subtree are strictly less than X.val, and all values in X's right subtree are strictly greater than X.val. This rule applies recursively to every descendant!",
            has_ocr=True,
            thumbnail_color="#3730a3",
            bullets=["Left subtree keys < node.val", "Right subtree keys > node.val", "Must hold recursively for all descendants"],
        ),
        SlidePage(
            page_number=7,
            title="DFS Traversals: Pre, In, and Post-order",
            extracted_text="Pre-order: Node, Left, Right (copying trees). In-order: Left, Node, Right (sorted output). Post-order: Left, Right, Node (deleting/freeing trees).",
            has_ocr=False,
            thumbnail_color="#1e3a5f",
            bullets=["Pre-order: Node -> Left -> Right", "In-order: Left -> Node -> Right", "Post-order: Left -> Right -> Node"],
        ),
        SlidePage(
            page_number=8,
            title="In-Order Traversal Yields Sorted Keys",
            extracted_text="Running an in-order traversal on any valid BST visits keys in strictly ascending sorted order in O(N) linear time without an extra sorting step.",
            has_ocr=False,
            thumbnail_color="#134e4a",
            bullets=["Visits smallest keys first, then root, then larger keys", "Produces sorted sequence in O(N) time", "Ideal for range queries & ordered iteration"],
        ),
        SlidePage(
            page_number=9,
            title="Worst-Case Degenerate BST",
            extracted_text="Inserting already-sorted input [1, 2, 3, 4, 5] into an unbalanced BST attaches every node as a right child. Height becomes N-1, collapsing into a linked list with O(N) search.",
            has_ocr=True,
            thumbnail_color="#3b0764",
            bullets=["Sorted inserts build a right-skewed chain", "Height degrades from log(N) to N - 1", "Lookup drops to O(N) worst-case"],
        ),
        SlidePage(
            page_number=11,
            title="Self-Balancing Solution: AVL Trees",
            extracted_text="AVL trees enforce |height(left) - height(right)| <= 1 at every node using single and double rotations, guaranteeing O(log N) worst-case performance.",
            has_ocr=False,
            thumbnail_color="#172554",
            bullets=["Balance factor restricted to -1, 0, or +1", "Uses LL, RR, LR, RL rotations after updates", "Guarantees O(log N) worst-case height"],
        ),
    ]

    chunks = [
        Chunk(
            id=f"ch-106b-p{p.page_number}",
            lecture_id=lec_id,
            source_type="pdf",
            location_type="page",
            page_number=p.page_number,
            text=f"{p.title}. {p.extracted_text}",
            tokens=max(18, int(len(p.extracted_text.split()) * 1.3)),
        )
        for p in slide_pages
    ]

    notes = LectureNotes(
        overview="Master **Binary Search Trees (BSTs)**: the recursive ordering invariant, why in-order traversal sorts keys for free, when trees degenerate into linked lists, and how AVL rotations restore O(log N) guarantees.",
        key_takeaways=[
            "BST invariant applies recursively to entire subtrees, not just immediate children.",
            "In-order traversal (Left, Node, Right) emits all keys in sorted order in O(N).",
            "Inserting sorted data degrades an unbalanced BST into an O(N) linked list.",
            "AVL rotations enforce |hL - hR| <= 1 for guaranteed O(log N) height.",
        ],
        topics=[
            NoteTopic(
                id="106b-top-1",
                title="The Recursive BST Invariant",
                tag="Core Rule",
                read_time="2 min read",
                citation=Citation(type="page", value=4, label="Slide 4", snippet="Left subtree < Node < Right subtree recursively"),
                summary="Every node's key cleanly partitions the entire left and right subtrees below it.",
                bullets=[
                    "All left descendants must be strictly less than node.val.",
                    "All right descendants must be strictly greater than node.val.",
                    "Checking only immediate children misses hidden invariant violations.",
                ],
                eli5_explanation="Like a library shelf divider: EVERYTHING to the left of 'M' is A–L, and everything to the right is N–Z—not just the two books right next to it!",
                mini_quiz=MiniQuiz(
                    question="Can a node in the right child's left subtree be smaller than the root?",
                    options=["Yes, if it is smaller than its parent", "No, it violates the global BST invariant", "Only during deletion"],
                    answer=1,
                    explanation="Every descendant in the root's right subtree must remain strictly greater than the root.",
                ),
            ),
            NoteTopic(
                id="106b-top-2",
                title="In-Order Traversal & Sorted Output",
                tag="Traversals",
                read_time="2 min read",
                citation=Citation(type="page", value=8, label="Slide 8", snippet="In-order traversal produces ascending sorted order"),
                summary="DFS traversals differ only in when you visit the current node relative to its subtrees.",
                bullets=[
                    "Pre-order copies tree structure; Post-order safely deletes bottom-up.",
                    "In-order (Left -> Node -> Right) yields ascending keys in O(N) time.",
                ],
                eli5_explanation="To read names in alphabetical order from the divider tree, finish the left shelf, read the divider card, then finish the right shelf.",
            ),
            NoteTopic(
                id="106b-top-3",
                title="Degenerate Trees & AVL Balancing",
                tag="Performance",
                read_time="3 min read",
                citation=Citation(type="page", value=9, label="Slide 9", snippet="Sorted input collapses BST into linked list"),
                summary="Input order dramatically affects unbalanced BST height, motivating self-balancing AVL trees (Slide 11).",
                bullets=[
                    "Inserting [1, 2, 3, 4, 5] forms a right-skewed chain of height N-1.",
                    "AVL trees restrict height difference to at most 1 via rotations.",
                ],
                eli5_explanation="If a book organizer leans all books on one side, finding one takes scanning the whole pile. AVL rotations re-center the pile automatically.",
            ),
        ],
        formulas=[
            NoteFormula(
                name="Balanced Binary Tree Height",
                formula="h = floor(log2(N))",
                explanation="Bounds the maximum comparison path length from root to leaf in a balanced tree.",
                citation=Citation(type="page", value=3, label="Slide 3"),
                breakdown=[
                    FormulaTermBreakdown(term="h", meaning="Maximum number of edges from root to deepest leaf"),
                    FormulaTermBreakdown(term="N", meaning="Total number of nodes stored in the BST"),
                ],
            ),
            NoteFormula(
                name="AVL Balance Factor",
                formula="BF(node) = height(left) - height(right) in {-1, 0, +1}",
                explanation="Whenever |BF| reaches 2 after an insert or delete, AVL performs rotations to rebalance.",
                citation=Citation(type="page", value=11, label="Slide 11"),
                breakdown=[
                    FormulaTermBreakdown(term="BF(node)", meaning="Signed height skew between left and right subtrees"),
                    FormulaTermBreakdown(term="{-1, 0, +1}", meaning="Permitted balanced states guaranteeing O(log N)"),
                ],
            ),
        ],
        checklist=[
            NoteChecklistItem(id="chk-106b-1", text="Verify recursive BST bounds using min/max limits", done=True, citation=Citation(type="page", value=4, label="Slide 4")),
            NoteChecklistItem(id="chk-106b-2", text="Trace Pre, In, and Post-order outputs on a 7-node tree", done=False, citation=Citation(type="page", value=7, label="Slide 7")),
            NoteChecklistItem(id="chk-106b-3", text="Sketch inserting [1,2,3,4,5] and identify AVL rotations", done=False, citation=Citation(type="page", value=9, label="Slide 9")),
        ],
    )

    slides = [
        PresentationSlide(
            id="ps-106b-1",
            slide_number=1,
            title="Binary Search Trees & AVL",
            subtitle="CS 106B • PDF Slide Deck Summary",
            bullets=[
                "BST recursive ordering invariant",
                "Pre-order, In-order, and Post-order DFS traversals",
                "Worst-case degenerate trees (O(N))",
                "Self-balancing AVL rotations (O(log N))",
            ],
            key_takeaway="Balancing height turns linear scans into logarithmic lookups.",
            timestamp_ref="Slide 1",
            citation=Citation(type="page", value=1, label="Slide 1"),
            speaker_notes="Introduce BSTs as ordered trees bridging arrays and linked lists.",
            layout="title",
        ),
        PresentationSlide(
            id="ps-106b-2",
            slide_number=2,
            title="The BST Invariant",
            subtitle="Recursive Ordering Rule",
            bullets=[
                "All keys in left subtree < node.val",
                "All keys in right subtree > node.val",
                "Must hold recursively for every descendant in subtree",
            ],
            key_takeaway="Check subtree min/max bounds—not just direct children.",
            timestamp_ref="Slide 4",
            citation=Citation(type="page", value=4, label="Slide 4"),
            speaker_notes="Draw a counterexample where a grandchild violates the root constraint.",
            layout="standard",
        ),
        PresentationSlide(
            id="ps-106b-3",
            slide_number=3,
            title="In-Order Traversal Sorts in O(N)",
            subtitle="Comparing DFS Traversal Orders",
            bullets=[
                "Pre-order (Node-L-R): serialize or clone a tree",
                "In-order (L-Node-R): emits keys in ascending order",
                "Post-order (L-R-Node): free children before parent",
            ],
            key_takeaway="Valid BST + In-order DFS guarantees sorted output.",
            timestamp_ref="Slide 8",
            citation=Citation(type="page", value=8, label="Slide 8"),
            speaker_notes="Highlight why in-order visits smallest keys before root and largest after.",
            layout="standard",
        ),
        PresentationSlide(
            id="ps-106b-4",
            slide_number=4,
            title="Avoiding Degenerate Trees with AVL",
            subtitle="Guaranteeing O(log N) Worst-Case",
            bullets=[
                "Sorted input creates a height N-1 linked list",
                "Unbalanced search falls from O(log N) to O(N)",
                "AVL rotations maintain |hL - hR| <= 1 automatically",
            ],
            key_takeaway="Self-balancing rotations protect against adversarial input order.",
            timestamp_ref="Slide 11",
            citation=Citation(type="page", value=11, label="Slide 11"),
            speaker_notes="Mention single (LL/RR) and double (LR/RL) rotations briefly.",
            layout="highlight",
        ),
    ]

    quiz = [
        QuizQuestion(
            id="qz-106b-1",
            question="Which DFS traversal outputs all keys of a valid BST in strictly ascending order?",
            options=["Pre-order", "In-order", "Post-order", "Level-order"],
            correct_answer=1,
            explanation="In-order visits Left -> Node -> Right, yielding ascending sorted keys (Slide 8).",
            citation=Citation(type="page", value=8, label="Slide 8"),
        ),
        QuizQuestion(
            id="qz-106b-2",
            question="What happens when inserting sorted values [1, 2, 3, 4, 5] into an unbalanced BST?",
            options=[
                "It stays perfectly balanced at height 2",
                "It collapses into a linked list with O(N) search",
                "It automatically triggers AVL rotations",
                "Duplicate keys are merged",
            ],
            correct_answer=1,
            explanation="Every new key attaches to the right, producing height N-1 and O(N) worst-case lookup (Slide 9).",
            citation=Citation(type="page", value=9, label="Slide 9"),
        ),
        QuizQuestion(
            id="qz-106b-3",
            question="What balance factor range does an AVL tree enforce at every node?",
            options=["[-1, 0, +1]", "[-2, 0, +2]", "[0, 1, 2]", "Unbounded"],
            correct_answer=0,
            explanation="AVL trees keep |height(left) - height(right)| <= 1 via rotations (Slide 11).",
            citation=Citation(type="page", value=11, label="Slide 11"),
        ),
    ]

    videos = [
        RecommendedVideo(
            id="vid-106b-1",
            title="MIT 6.006: Binary Trees & AVL Trees",
            channel="MIT OpenCourseWare",
            url="https://ocw.mit.edu/search/?q=6.006+binary+trees+avl",
            thumbnail_url="https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=600&auto=format&fit=crop&q=80",
            duration="51:08",
            platform="MIT OCW",
            description="Rigorous MIT lecture covering BST invariants, subtree heights, and AVL rotation proofs.",
            topics=["BST", "AVL", "MIT OCW"],
            relevance_score=98,
        ),
        RecommendedVideo(
            id="vid-106b-2",
            title="Binary Search Trees in 4 Minutes",
            channel="Michael Sambol",
            url="https://www.youtube.com/results?search_query=binary+search+trees+in+4+minutes+michael+sambol",
            thumbnail_url="https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=600&auto=format&fit=crop&q=80",
            duration="04:12",
            platform="YouTube",
            description="Crisp animated recap of search, insert, and delete operations on a BST.",
            topics=["Visual Recap", "Insertion", "Deletion"],
            relevance_score=95,
        ),
        RecommendedVideo(
            id="vid-106b-3",
            title="Stanford CS106B Programming Abstractions",
            channel="Stanford Online",
            url="https://www.youtube.com/results?search_query=Stanford+CS106B+binary+search+trees",
            thumbnail_url="https://images.unsplash.com/photo-1522202176988-66273c2fd55f?w=600&auto=format&fit=crop&q=80",
            duration="Lecture",
            platform="Stanford",
            description="Official Stanford CS106B lectures exploring recursive trees and traversals.",
            topics=["Stanford", "Recursion", "Data Structures"],
            relevance_score=93,
        ),
    ]

    return Lecture(
        id=lec_id,
        title="Binary Search Trees & Self-Balancing AVL",
        course_code="CS 106B",
        instructor="Prof. Julie Zelenski",
        type="pdf",
        page_count=12,
        created_at="2025-01-08T14:30:00",
        file_size="4.2 MB",
        status="ready",
        is_demo=True,
        slides=slide_pages,
        chunks=chunks,
        notes=notes,
        presentation_slides=slides,
        recommended_videos=videos,
        quiz=quiz,
    )


def seed_and_index(force_demo: bool = True) -> None:
    """Seeds demo lectures on a fresh DB and ensures every stored lecture is indexed in memory."""
    existing = db.get_all_lectures()
    if force_demo and not existing:
        db.save_lecture(_cs229_lecture())
        db.save_lecture(_cs106b_lecture())
    else:
        db.reindex_all_lectures()
