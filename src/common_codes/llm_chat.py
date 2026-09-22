#!/user/zhao/miniconda3/envs/torch-0
# -*- coding: utf_8 -*-
# @Time : 2026/3/16 21:52
# @Author: ZhaoKe
# @File : llm_chat.py
# @Software: PyCharm
import os
import re
import json
import subprocess
from openai import OpenAI

api_config = json.load(open("./private/api_config.json"))
def extract_content(text, re_pattern, pattern):
    modeling_text = ""
    modeling_pattern = re.compile(re_pattern, re.DOTALL)
    modeling_match = modeling_pattern.search(text)
    if modeling_match:
        modeling_text = modeling_match.group(1).strip()
    elif f"```{pattern}" in text:
        modeling_text = text.split(f"```{pattern}")[1].strip()
        modeling_text = modeling_text.split("```")[0].strip()
    else:
        modeling_text = text.strip()
    return modeling_text

def llm_chat(prompt, system_prompt="You are a excellent assistant.", model_name="deepseek", user_name="zk"):
    """Official usage of Deepseek official website"""
    api_key = api_config[model_name]["api_key"]
    client = OpenAI(api_key=api_key, base_url=api_config[model_name]["base_url"])
    # elif user_name == "wyl":
    #     client = OpenAI(api_key="sk-c2be77af71eb44b098122f9278d24b0a", base_url=api_config[model_name]["base_url"])  # wyl
    # elif user_name == "fyd":
    #     client = OpenAI(api_key="sk-fdff3385f322437b84a0abb609403996", base_url=api_config[model_name]["base_url"])  # fyd
    print(f"calling {model_name} of {user_name}")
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
        model=api_config[model_name]["model"],
        stream=False,
        temperature=0.2,
    )
    # 获取 token 使用情况
    print(f"提示 tokens: {chat_completion.usage.prompt_tokens}")
    print(f"完成 tokens: {chat_completion.usage.completion_tokens}")  # 响应的tokens
    print(f"总 tokens: {chat_completion.usage.total_tokens}")

    # 响应内容
    # print(f"响应: {chat_completion.choices[0].message.content}")

    result = chat_completion.choices[0].message.content
    return result
   
def execute_code_subprocess(solver_code: str, save_filename: str = "solver_code_exe_result.txt", max_time: int = 60):
    """执行求解代码"""
    # res = None
    try:
        res = subprocess.run(["python", "-c", solver_code], capture_output=True, text=True, check=True, timeout=max_time)
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        print(f"Output: {e.output}")
        return "code-1, Error, check the code and generate again."
    except subprocess.TimeoutExpired as e:
        print(f"Error: {e}")
        print(f"Output: {e.output}")
        # print(os.system("kill -9 "))
        return "code-1, Error, it's Timeout, may be infinite loop, check the code and generate again."
    print("Execution Succeeded, result:")
    print(res.stdout)
    if save_filename:
        with open(save_filename, "w", encoding="utf-8") as f:
            f.write(res.stdout)
    return res.stdout


if __name__ == "__main__":
    question_text = "Minimize the total operational cost of a power generation system over six periods, consisting of Type 0 and Type 1 generators. The cost includes a fixed base cost of 80 units per generator per period, a power generation cost of 4 units per MW produced, and startup costs of 354 units for Type 0 generators and 347 units for Type 1 generators. The system must meet the following demand in each period: 201 MW in period 0, 191 MW in period 1, 182 MW in period 2, 190 MW in period 3, 194 MW in period 4, and 168 MW in period 5. Each Type 0 generator can produce between 34 MW and 127 MW, and no more than 4 Type 0 generators can operate in any period. Each Type 1 generator can produce between 35 MW and 129 MW, and no more than 1 Type 1 generator can operate in any period. The total maximum power output of all generators in each period must be at least 15% higher than the demand for that period, ensuring a reserve margin. For Type 0 generators, the number of operational generators in any period cannot exceed the number from the previous period plus the number started in the current period, and the same applies to Type 1 generators. The number of generators and startup decisions must be integers. The goal is to determine the optimal number of generators to operate, their power output levels, and startup decisions to minimize total costs while satisfying all constraints."
    prompt_template = "Now the user asks you to solve an optimization reasoning problem, you should model the following optimization problem and return the corresponding Pyomo code. In Pyomo, all constraints must be formulated using using '<=', '>=', or '=='. If you need to use '>' or '<', you can introduce a very small value to transform the inequality. Please note that the following solvers are available for use: 'glpk', 'cbc', 'ipopt', 'scip'. Other solvers should not be utilized.\n{}".format(question_text)

    # print(llm_chat("describe the zhijiang city Hubei Province.", model_name="ecnu_deepseek", user_name="fyd"))
    print(llm_chat(prompt_template, model_name="run_api", user_name="zk"))
