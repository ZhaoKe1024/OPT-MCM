# Problem B: Pricing of "Photo-for-Money" Tasks

"Photo-for-Money" is a self-service model under the mobile Internet. Users download an APP, register as a member of the APP, and then take on tasks that require taking photos (e.g., going to a supermarket to check the shelf placement of a certain product) from the APP, earning the remuneration set by the APP for the tasks. This mobile Internet-based self-service crowdsourcing platform provides various business inspections and information collection for enterprises. Compared with traditional market survey methods, it can significantly reduce survey costs, effectively ensure the authenticity of survey data, and shorten the survey cycle. Therefore, the APP becomes the core of the platform's operation, and the task pricing in the APP is a core element. If the pricing is unreasonable, some tasks may be ignored, leading to the failure of product inspections.

Attachment 1 contains task data from a completed project, including the location, pricing, and completion status of each task ("1" indicates completed, "0" indicates not completed). Attachment 2 contains member information data, including the member's location, credit value, the task pre-order start time and pre-order limit given based on their credit. In principle, the higher the member's credit, the earlier they can start selecting tasks, and the larger their quota (task allocation is actually based on the proportion of the pre-order limit). Attachment 3 contains task data for a new inspection project, with only the location information of the tasks.

Please complete the following problems:

1. Study the task pricing rules in the project of Attachment 1 and analyze the reasons for uncompleted tasks.
2. Design a new task pricing scheme for the project in Attachment 1 and compare it with the original scheme.
3. In practice, multiple tasks may be concentrated in a location, leading to user competition. One consideration is to bundle these tasks together and publish them as a package. Under this consideration, how should the previous pricing model be modified, and what impact will it have on the final task completion?
4. Provide your task pricing scheme for the new project in Attachment 3 and evaluate the implementation effect of this scheme.

Attachment 1: Completed_project_task_data.xls

Attachment 2: Member_information_data.xlsx

Attachment 3: New_project_task_data.xls
