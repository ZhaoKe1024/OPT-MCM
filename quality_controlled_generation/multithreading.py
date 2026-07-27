#!/user/zhao/miniconda3/envs/torch-0
# -*- coding: utf_8 -*-
# @Time : 2026/02/28 20:46
# @Author: ZhaoKe
# @File : multithreading.py
# @Software: trae
import time
import threading
from queue import Queue
from copy import deepcopy
import traceback

class ProcessingThread(threading.Thread):
    def __init__(self, task_queue, process_func, results, timeout=240, max_retries=3):
        super().__init__()
        self.task_queue = task_queue
        self.timeout = timeout
        self.max_retries = max_retries
        self.results = results
        self.process_func = process_func
        self.lock = threading.Lock()

    def run(self):
        while True:
            task = self.task_queue.get()
            if task is None:  # Termination signal
                self.task_queue.task_done()
                break
                
            ind, sample= task
            item_start_time = time.time()
            
            # Call API processing (with retry logic)
            for attempt in range(self.max_retries):
                try:
                    
                    # Processing location
                    print(f"Item[{ind}] processed, sample: {sample}")
                    result = self.process_func(*sample)
                    print(f"Item[{ind}] result: {result}")
                    with self.lock:
                        self.results[ind] = result
                    break  # Exit retry on success
                except Exception as e:
                    if attempt == self.max_retries - 1:
                        error_msg = f"Item {ind} failed after {self.max_retries} attempts: {str(e)}"
                        with self.lock:
                            print(error_msg)
                            self.results[ind] = None
                    traceback.print_exc()
                    time.sleep(2 ** attempt)  # Exponential backoff
            
            item_end_time = time.time()
            with self.lock:  # Thread-safe printing
                print(f"Item[{ind}] processed, cost: {item_end_time - item_start_time:.2f}s")
            
            self.task_queue.task_done()

def cube(w,h,l):
    time.sleep(2)
    return w*h*l

def multithreading_exe(samples, thread_num: int=3, max_retries: int=3, timeout: int=480, desc: str="Multi-Threading Task.", process_func=None):
    # multithreading_exe(samples, thread_num=8, max_retries=3, timeout=480, desc="Multi-Threading Task.", process_func=None)
    MAX_RETRIES = max_retries if max_retries else 3
    TIMEOUT = timeout if timeout else 480
    NUM_THREADS = thread_num if thread_num else 3
    results = {}
    print(f"Start multithreading_exe, Task description: {desc}")
    start_time = time.time()
    task_queue = Queue(maxsize=NUM_THREADS*2)
    threads = []
    if samples:
        samples = samples
    else:
        raise ValueError("samples must be provided.")
        return None
    for _ in range(NUM_THREADS):
        t = ProcessingThread(task_queue=task_queue, timeout=TIMEOUT, max_retries=MAX_RETRIES, results=results, process_func=process_func)
        t.start()
        threads.append(t)

    for i, sample in enumerate(samples):
        results[i] = None
        task_queue.put((i, sample))
    
    # Add termination signals
    for _ in range(NUM_THREADS):
        task_queue.put(None)
    
    # Wait for all tasks to complete
    task_queue.join()
  
    # Ensure threads exit
    for t in threads:
        t.join()
    
    total_time = time.time() - start_time
    if desc:
        print(f"{desc}\n All tasks completed! Total time: {total_time:.2f}s, Items processed: {len(samples)}")   
    else:
        print(f"All tasks completed! Total time: {total_time:.2f}s, Items processed: {len(samples)}")   

    return results
