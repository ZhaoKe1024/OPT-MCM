#!/user/zhao/miniconda3/envs/torch-0
# -*- coding: utf_8 -*-
# @Time : 2026/02/28 20:46
# @Author: ZhaoKe
# @File : multithreading.py
# @Software: trae
import os
import pdb
import json
import time
import threading
from queue import Queue
from copy import deepcopy
import traceback
from openai import OpenAI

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
            if task is None:  # 终止信号
                self.task_queue.task_done()
                break
                
            ind, sample= task
            item_start_time = time.time()
            
            # 调用API处理（包含重试逻辑）
            for attempt in range(self.max_retries):
                try:
                    
                    # 处理的地方
                    print(f"Item[{ind}] processed, sample: ...")
                    result = self.process_func(*sample)
                    print(f"Item[{ind}] result: ...")
                    with self.lock:
                        self.results[ind] = result
                    break  # 成功则退出重试
                except Exception as e:
                    if attempt == self.max_retries - 1:
                        error_msg = f"Item {ind} failed after {self.max_retries} attempts: {str(e)}"
                        with self.lock:
                            print(error_msg)
                            self.results[ind] = None
                    traceback.print_exc()
                    time.sleep(2 ** attempt)  # 指数退避
            
            item_end_time = time.time()
            with self.lock:  # 线程安全打印
                print(f"Item[{ind}] processed, cost: {item_end_time - item_start_time:.2f}s")
            
            self.task_queue.task_done()

def cube(w,h,l):
    time.sleep(2)
    return w*h*l

def multithreading_exe(samples, thread_num: int=3, max_retries: int=3, timeout: int=480, desc: str="Multi-Threading Task.", process_func=None):
    # multithreading_exe(samples, thread_num=6, max_retries=3, timeout=180, desc="Multi-Threading Task.", process_func=None)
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
    
    # 添加终止信号
    for _ in range(NUM_THREADS):
        task_queue.put(None)
    
    # 等待所有任务完成
    task_queue.join()
  
    # 确保线程退出
    for t in threads:
        t.join()
    
    total_time = time.time() - start_time
    if desc:
        print(f"{desc}\n All tasks completed! Total time: {total_time:.2f}s, Items processed: {len(samples)}")   
    else:
        print(f"All tasks completed! Total time: {total_time:.2f}s, Items processed: {len(samples)}")   

    return results


llm_config = json.load(open("./private/llm_config.json", "r", encoding="utf-8"))
dpsk_config = llm_config["deepseek_chat"]

def llm_chat(prompt, system_prompt="You are a excellent assistant."):
    """Official usage of Deepseek official website"""
    client = OpenAI(api_key=dpsk_config["api_key"], base_url=dpsk_config["base_url"])
    print(f"calling DeepSeek-V4-Flash.")
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model=dpsk_config["model_name"],
        stream=False,
        temperature=0.35,
    )
    # 获取 token 使用情况
    print(f"提示 tokens: {chat_completion.usage.prompt_tokens}")
    print(f"完成 tokens: {chat_completion.usage.completion_tokens}")  # 响应的tokens
    print(f"总 tokens: {chat_completion.usage.total_tokens}")

    # 响应内容
    # print(f"响应: {chat_completion.choices[0].message.content}")

    result = chat_completion.choices[0].message.content
    return result

def translate_func(context, data_path):
    translate_prompt = """Translate the following text into English.

Enter text:
<input>
{input_context_text}
</input>

Output English text:：
<output>
{output_English_text}</output>"""
    input_prompt = translate_prompt.replace("{input_context_text}", context)
    response = llm_chat(input_prompt)
    with open(data_path, "w", encoding="utf-8") as f:
        f.write(response)

if __name__ == "__main__":
    import os
    mt_params = []
    save_root_dir = "C:/Users/culle/Documents/PythonProjects/OPT-MCM/dataset/"
    for problem_dir in os.listdir(save_root_dir):
        data_dir = os.path.join(save_root_dir, problem_dir)
        if not os.path.isdir(data_dir):
            continue
        for fname in os.listdir(data_dir):
            data_path = os.path.join(data_dir, fname)
            if not data_path.endswith(".md"):
                continue
            context = None
            with open(data_path, "r", encoding="utf-8") as f:
                context = f.read()
            mt_params.append((context, data_path))
    print(len(mt_params))
    pdb.set_trace()
    translate_func(mt_params[0][0], mt_params[0][1])
    pdb.set_trace()
    multithreading_exe(mt_params[1:], thread_num=3, max_retries=3, timeout=180, desc="Test Multi-Threading Task.", process_func=translate_func)
    # print(results)
