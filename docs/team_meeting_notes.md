### Note: These were the main meetings, we had frequent check-ins and discussions via Discord as our main communication platform. However, for when we met in person these were the “big changes” and notes listed the main topics/actions done and not everything.

## Date: Nov 4, 2026

#### Main Meeting Topic: Deciding the concept we want to pursue for project 2.

Meeting Notes:

Looking through Web Server, CPU Scheduling, and Extending the S3 Speed Scaling Simulator were the main options, as those interested us out of the rest of the options specified and/or mentioned in the Project 2 document.
Discarded the web server idea because it did not interest any of us; out of the 3 options we selected, it is not an actual web server, but rather the underlying logic and components behind the server and functionality. So now we are mainly looking at S3 Speed Scaling vs CPU Scheduling.
Looking through S3 Speed Scaling, it seems promising; however, the architecture seems very confusing and very vast and requires in-depth understanding and knowledge. However, due to us having other classes and obligations, our biggest constraint is time. Having to actually understand and adapt the S3 Speed Scaling code that we are adding to is not possible within our schedules. Ultimately, we chose to discard this project idea as well.
CPU Scheduling seems interesting and we could learn from it, as well as keep up with the content that we are learning in class as well. Rather than us reaching back to the beginning lecture notes.
Looking at the different features that we plan to have for the CPU scheduler simulator, such as implementing FCFS, SJF, and Round Robin and working out the layout of the other components we plan to have
Looking at CPU scheduling, Python or C++ are all desirable languages. We still feel comfortable with C. We will ask in lecture tomorrow if we are allowed to use a language outside of C, or if it must be C.



## Date: Nov 23, 2026
Main Meeting Topic: Division of Group Labour

Meeting Notes: 
Divided up the work into three independent modules, so that way all 3 of us could work in parallel with minimal merge conflicts
* Parth: Handles simulation engine (`engine.py`), scheduler interface (`base.py`), FCFS, SJF, SRTF 

* Ebi: Will be handling the Round Robin, CFS, Lottery + Metrics (`metrics.py`) + workload presets (`workloads.py`)

* Mussa: Will be handling the Streamlit GUI (`app.py`), Plotly Gantt visualization (`visualizer.py`) & Batch Runner (`runner.py`) + Makefile (`Makefile`)

Talking about how our GUI would look like:
We want a homescreen
Good settings
Ability to see the algorithms in a way that's good for an average person
Comparison Display
Summary Display
And any other time-permitting features that we can add
Walked through our schedules and timelines to see if any of us are busy that other group members can take over and help out to lighten the load from another member
Jotted down future potential meetings and/or quick check-ins with each other in the future that we can foresee today (specifically having a check-in/meeting tomorrow)
For future meetings talk about: Where we are, what are guidelines are/path for the upcoming days, etc. To ensure that we hold each other accountable.

## Date: Dec 1, 2026
Main Meeting Topic: `integration` branch

For this meeting, we worked on the `integration` branch and combined all of our parts together into one, so that way we can prepare PR to main and submit the project.
For my part, I replaced the mock data with the real data provided
After everything was merged just a few things were missing (2 of the scheduling algorithms, some documents yet to be uploaded, and other minor issues.)


## Date: Dec 2, 2026
Main Meeting Topic: `integration` branch


Continued working on the `integration` branch combining the last two scheduling algorithms we had (SJF and SRTF)
Finished up the `integration` branch by completing merging and combining all of the separate parts into one.
Worked on the documents (functionality document, AI declaration, and planned for the other documents that we need to push to our git repository)
Finished up the documents and updated previous documents (README, ai_declaration, etc)
Preparing for the submission on Dec 4th (and if needed use the free extension of up to 48 hours)


## Outside of the scheduled in-person meetings

Our primary form of communication was done through Discord. Evidence of such (as stated by our README) is on Discord. We held in-person meetings for the main and important things, however for check-ins and questions we have as we were working on our parts was communicated through Discord and not noted in this document. 
