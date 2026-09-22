#!/user/zhao/miniconda3/envs/torch-0
# -*- coding: utf_8 -*-
# @Time : 2026/05/18 01:03
# @Author: ZhaoKe
# @File : evaluate_main.py
# @Software: trae

import json
import pdb
import os
from src.common_codes.multithreading import multithreading_exe

llm_config = json.load(open("./call_config/zk_config.json", 'r', encoding='utf-8'))


def build_command_Bench(reports_dir, method, model_name="ling3flash", plugin=""):
    mt_params_tuples = []
    for problem_name in os.listdir(reports_dir):
        report_fname = os.path.join(reports_dir, problem_name, "solution_report.md")
        if os.path.exists(report_fname):
            year = problem_name[5:9]
            problem_id = problem_name[9]
            rubric_fname = f"./runs/rubric_coevolve/{problem_name}/aggregated/aggregated_refined_rubric.json"
            problem_fname = f"./dataset/{problem_name}/problem.md"
            problem_analysis_fname = f"./runs/problem_analysis_prompts/{problem_name}/problem_analysis.md"
            assert os.path.exists(problem_fname), f"problem_fname not exists: {problem_fname}"
            assert os.path.exists(problem_analysis_fname), f"problem_analysis_fname not exists: {problem_analysis_fname}"
            assert os.path.exists(rubric_fname), f"rubric_fname not exists: {rubric_fname}"
            mt_params_tuples.append((report_fname, rubric_fname, problem_fname, problem_analysis_fname, problem_name, problem_id, year))
    # pdb.set_trace()
    mt_params = []
    for report_path, rubric_fname, problem_fname, problem_analysis_fname, problem_name, problem_id, year  in mt_params_tuples:
        command_text = "python ./src/rubric_workflow/workflow/evaluate_aggregated_report.py"
        command_text += " --report "+report_path
        command_text += " --problem-path "+problem_fname
        command_text += " --problem-analysis "+problem_analysis_fname
        command_text += " --rubric "+rubric_fname
        print(problem_fname)
        print(problem_analysis_fname)
        print(rubric_fname)
        print(report_path)
        # model_name = "deepseekv4pro"
        # i = 0
        command_text += " --output-dir "+f"./experiments/baseline-{method}-{model_name}{plugin}/CUMCM{year}{problem_id}/scores/score.md"
        deepseek_config = llm_config["deepseek_reasoner"]
        command_text += " --model "+deepseek_config['model_name']
        command_text += " --base-url "+deepseek_config['base_url']
        command_text += " --api-key "+deepseek_config['api_key']
        print("execute:", command_text)
        mt_params.append((command_text,))
    print(f"total num: {len(mt_params)}")
    # pdb.set_trace()
    multithreading_exe(mt_params, thread_num=8, max_retries=1, timeout=180, desc="Multi-Threading Task.", process_func=os.system)


if __name__ == "__main__":
    build_command_Bench(reports_dir = "./experiments/baseline-openclaw-qwen37max/", method="openclaw", model_name="qwen37max", plugin="")
