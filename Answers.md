Part 2:
Smart Mode routing
I implemented routing logic via an initial prompt to filter out hate content, and then classify the user query into different categories, the query then goes to different services for further processing

Context Management:
To prevent token limits, conversation history is converted into a summarized json.

Image Input feature:
Image is uploaded and stored in a storage, and then workers poll relevant info to process the images

Summarization:
Text is converted into chunks, and then chunks are sent to gemini to be summarized to prevent token limits, for context, we can pull previous summary from db for the current session
