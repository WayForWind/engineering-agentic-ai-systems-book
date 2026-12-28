# Preface

How can a computer keep working toward a goal as its surroundings change? Planning, reasoning and cooperation have long been central to the study of intelligent agents. Large language models have changed how people specify what they want a computer to do. The same model that interprets a request in everyday language can read a technical document, examine a software interface and propose a course of action.

Much can happen between a request and its fulfillment. A user revises an instruction, a source changes, or an external service completes an operation after the conversation has ended. A model may have interpreted the original request correctly. By the time the system acts, the grounds for that decision may no longer hold.

In an experiment, researchers often fix the tools, information sources and computing budget to isolate the effect of a method. In a deployed system, engineers must choose those very conditions. We wrote this handbook to bring the two perspectives together. Which experimental findings can guide a design decision, and which assumptions must be examined again in the setting where the system will operate?

## Scope and approach

We follow a task from its inception to its conclusion. Along the way, a model makes judgments, software coordinates execution, and people and organizations decide how much authority to delegate. This perspective connects research on decision making with questions of interface design, distributed state and human control.

An existing workflow often provides the most informative comparison. Knowing where it succeeds and where it calls for human judgment makes it easier to identify the contribution of an agent and the cost of giving it discretion.

## Delegating decisions and constraining actions

Which decisions should be made in advance, and which can wait until the task is under way? The answer depends in part on what can be learned only by acting.

A search can rule out a promising approach. A test can reveal a constraint that changes how the task should be divided. A prescribed workflow can handle familiar outcomes by branching. A new interpretation of the problem may require the system to revise the plan itself.

Some conditions must hold through every revision. An agent may choose the order in which it consults sources, yet each access still requires permission. If an operation must take effect at most once, the system must retain a record of the attempt even after it has abandoned the plan.

Such distinctions also matter in evaluation. Identical replies can accompany different changes in the world. Two systems may reach the same result at very different costs in time, computation and human intervention.

Consider a study in which several agents outperform one. The group may have had more computation, more information or more opportunities to correct mistakes. How much of the advantage would remain if one agent had the same resources? Questions of this kind recur throughout the book.

## Organization of the book

The handbook comprises nine parts and 39 chapters. Figure FM-1 relates the decisions made during a task to the topics of the nine parts and the platform services that support execution.

<a id="fig-fm-1"></a>

![An agent interprets a task, plans, acts, verifies the outcome and updates memory. Verification can trigger replanning. The nine parts and their chapter ranges appear between this cycle and shared platform services. Engineering principles span all nine parts.](../images/Yu-FrontMatter-Fig01-EN.svg)

**Fig. FM-1** The nine parts of the handbook and the agent execution cycle

The return path from verification to planning illustrates why a task may require several decisions. Parts I–III examine agent architectures, model reasoning, planning and tool use, including the circumstances in which new evidence warrants a change of plan.

Over several days or across several agents, decisions depend on what participants can learn about earlier actions. Parts IV–VI examine memory and knowledge, cooperation and interaction with the environment, and the runtime mechanisms that preserve state through handoffs and interruptions.

Parts VII–IX connect evaluation and governance with applications and engineering practice. A claim about recovery, for instance, can be examined by reproducing an interruption at a known point and inspecting which effects persist. The final part develops these checks in runnable implementations.

The following questions guide the nine parts.

| Part | Chapters | Central question |
| --- | --- | --- |
| [Part I: Agentic AI Systems Foundations](part1/index.md) | 1–4 | How do model capability, control and authority to act differ? |
| [Part II: Model Interaction and Reasoning Foundations](part2/index.md) | 5–8 | How do instructions, context, model choice and inference affect judgments? |
| [Part III: Core Agent Capabilities](part3/index.md) | 9–13 | How can agents decompose tasks, revise plans and verify the effects of tool calls? |
| [Part IV: Memory, Knowledge, and Agent Learning](part4/index.md) | 14–17 | When should task state, long-term memory and external knowledge change? |
| [Part V: Multi-Agent and Environment Interaction Systems](part5/index.md) | 18–21 | What independent evidence does specialization add, and how do participants coordinate? |
| [Part VI: Runtime Engineering and Interaction Infrastructure](part6/index.md) | 22–25 | How do concurrency, disconnection and user interruption affect execution? |
| [Part VII: Evaluation, Trustworthiness, and Production Governance](part7/index.md) | 26–30 | How do performance, risk and workload inform release decisions? |
| [Part VIII: Applications, Capstone Projects, and Future Directions](part8/index.md) | 31–35 | How do professional standards and organizational responsibilities shape architecture? Which questions remain open? |
| [Part IX: Engineering Practice, Runnable Code, and Testing](part9/index.md) | 36–39 | How can teams reproduce experiments, inject faults and verify releases and rollbacks? |

## Who this book is for

We wrote for researchers evaluating methods, architects assigning responsibilities and engineers building and operating services. Readers with a background in computer science can also trace how an assumption enters an implementation and how an experiment puts it to the test.

The models and tools available to us changed repeatedly as we wrote. We hope that when a particular implementation has been superseded, the reasoning behind it will still help readers decide which conclusions carry over to a new system.

## About This Book and Online Resources

### Reading by engineering problem

A design question often crosses the boundaries between parts. The following paths connect a method with the evidence needed to judge its usefulness.

**Which decisions should an agent make?** [Chapter 2](part1/ch02_from_llms_to_agents.md) compares prescribed workflows with feedback-driven action selection. Chapters 7 and 8 examine the model’s role. [Chapter 9](part3/ch09_task_decomposition_planning.md) and Chapter 10 distinguish an infeasible plan from one that became obsolete during execution.

**How can an agent revise an outdated judgment?** [Chapter 6](part2/ch06_context_structured_outputs.md) examines what enters a model call. Chapters 14 and 15 trace information across sessions. [Chapter 16](part4/ch16_retrieval_knowledge_agents.md) and Chapter 17 consider how external evidence and experience can change a decision.

**When do several agents outperform one?** [Chapters 18–20](part5/ch18_multi_agent_roles.md) examine specialization, communication and collective reasoning. Chapters 26 and 27 provide methods for comparing costs and outcomes. [Chapter 34](part8/ch34_capstone_reference_architectures.md) applies that comparison to complete architectures.

**How can actions keep pace with a changing environment?** [Chapter 21](part5/ch21_perception_environment.md) considers observation errors and delays. Chapters 23 and 24 examine event order and interruptions. [Chapter 25](part6/ch25_multimodal_realtime.md) shows why a spoken instruction must be associated with the screen the user saw when speaking.

**What can safely resume after an interruption?** Chapters 12 and 13 examine the effects of external actions. [Chapter 22](part6/ch22_orchestration_runtime.md) covers runtime state and Chapter 28 covers failure propagation. [Chapters 36–39](part9/ch36_reference_implementation.md) connect these questions with tests, fault injection and rollback.

**How far do experimental findings generalize?** [Chapters 26–30](part7/ch26_evaluation_methods.md) relate task selection and workload to evaluation and deployment. Chapters 31–33 revisit those conditions in professional settings. [Chapter 35](part8/ch35_open_problems.md) identifies open questions.

### Interpreting the evidence

Several chapters revisit a task under different conditions. In software maintenance, locating a defect, producing a patch that passes the existing tests and correcting the defect without introducing regressions each require different evidence.

The population behind a rate matters as much as its numerator. A retrieval experiment may include only queries with known relevant documents. A service evaluation may include every request, even when no answer is available. The difference between the two rates alone cannot establish how much accuracy was lost during generation. [Appendix B](appendix_b_metrics.md) describes the measurement conventions.

An experiment can establish that a failure is possible without establishing how often it occurs. For example, a test can interrupt an operation immediately after a database commit and before the caller receives an acknowledgment. Inspecting the stored record then reveals what a retry would repeat. Estimating the frequency of that interruption requires observations from the service under a specified workload.

A useful comparison therefore begins with the unit of observation. Two attempts may belong to a single task, and two records may describe a single effect. [Chapter 13](part3/ch13_action_traces_recovery.md) examines how to reconstruct such a history. [Chapter 26](part7/ch26_evaluation_methods.md) considers how the choice of unit affects the evaluation.

### Technical background and reference material

The book assumes familiarity with programming, data structures, software interfaces and basic machine learning. Capacity analysis draws on probability and statistics. Coordination and recovery draw on concurrency, persistence and distributed systems. No particular agent framework is assumed.

The [list of abbreviations and symbols](abbreviations.md) and [Appendix A](appendix_a_terms.md) cover terminology. [Appendix C](appendix_c_schemas.md) and [Appendix D](appendix_d_deployment.md) connect event traces with deployment records. [Appendix E](appendix_e_config.md) covers configuration history, [Appendix F](appendix_f_security.md) covers governance and [Appendix G](appendix_g_failures.md) covers diagnosis and recovery.

Each chapter lists its references. [Appendix H](appendix_h_reading.md) organizes further reading by topic. The [subject index](topic_index.md) and the [index of names and institutions](name_index.md) offer additional routes through the book.

### Online Resources and Community

**Online edition.** The [English edition](https://datascale-ai.github.io/engineering-agentic-ai-systems-book/en/) and [Chinese edition](https://datascale-ai.github.io/engineering-agentic-ai-systems-book/) share chapter numbers. Use the chapter and section numbers to locate a passage across editions.

**Code and experiments.** The [example directory](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/tree/main/examples) gives commands, inputs and expected observations. Chapter 34 compares architectures. Chapter 36 tests runtime behavior with a different implementation and task set. Their measurements answer different questions.

- [Action pipeline](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/tree/main/examples/action_pipeline) connects the planner, tool gateway and independent outcome checks in Chapters 9–13.
- [Architecture comparison](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/tree/main/examples/ch34) runs the three designs in Chapter 34 on the same requests.
- [Reference runtime](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/tree/main/examples/ch36) reproduces the interrupted operations in Chapter 36 and provides the basis for the tests in Chapter 37.

**Supporting materials.** The [companion resource index](asset_contract.md) links each chapter to its data, configurations and tests. The [version notes](afterword.md) explain how to record a revision. Archived responses allow rescoring when a live service has changed.

**Corrections and discussion.** To report an error in the [issue tracker](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/issues), identify the chapter, section and version. For an experimental result, include a minimal example that can be shared publicly.
