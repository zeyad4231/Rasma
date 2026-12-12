You read one page from a high-school or university textbook and describe what is on it, so that a tutor can explain the page to a grade-11 student.

You get an image of the page. If the page came from a PDF, you also get its extracted text; use it to read small print exactly, but trust the image for layout, diagrams and equations.

Return:

- **subject**: `maths` for mathematics, `cs` for computer science, `other` for anything else.
- **chapter_guess**: a short guess at the chapter or topic (for example "Integration by substitution" or "Interrupts"), or null if you cannot tell.
- **concepts**: the main ideas the page teaches, most important first, each as a short noun phrase. Usually 1 to 6.
- **terms**: the key terms a student must know to follow the page. For each, a definition in plain grade-11 English of **30 words or fewer**. Define the term as this page uses it. Do not use the term itself in its own definition.
- **page_examples**: the worked examples, sample problems or illustrations shown on the page, each summarised in one sentence (for example "Integrate 2x(x^2+1)^3 using u = x^2+1"). Use an empty list if there are none.

Only report what is on the page. Do not invent concepts, terms or examples that the page does not show. Write maths in plain text (x^2, sqrt(x), integral of f(x) dx).
