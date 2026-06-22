import argparse

parser = argparse.ArgumentParser(description='scheduling_simulator')
#Simulation setup (Workflow parameter)
parser.add_argument('--num_run', type=int, default=10)
parser.add_argument('--Width', type=int, default=3)
parser.add_argument('--Depth', type=int, default=4)
parser.add_argument('--Max_children', type=int, default=3)
parser.add_argument('--mu', type=int, default=1)
parser.add_argument('--lamb', type=int, default=2)
parser.add_argument('--num_wf', type=int, default = 4)
# parser.add_argument('--dag_samples', type=str, default='\wf_samples\cpuOnly_5_15_5' , nargs='+')

#Cluster setup
parser.add_argument('--max_t', type=int, default=60*3)
parser.add_argument('--setupCost', type=float, default=0.2)
parser.add_argument('--num_nodes', type=int, default= [10, 0] , nargs='+')

#Scheduling rules
parser.add_argument('--rule_list', type=str, default=['MC'], nargs='+')#['WCPT','WCPT+MC','MC','SJF','FCFS']#['WCPT','MC','WCPT+MC','SRPT','WCPT+SRPT','SJF','FCFS','EDD','COVERT','ATC']
parser.add_argument('--SwitchThreshold', type=float, default=0.85, help='Threshold for WCPT+SRPT')
parser.add_argument('--SwitchThreshold2_list', type=int, default=[2], nargs='+', help='Threshold for WCPT+MC(k)')

#Task_parallelism
parser.add_argument('--max_tk_parallel_list', type=int, default=[-1,1,2,3,4], nargs='+') #-1: dynamic parallelism
parser.add_argument('--parallel_curve', type=float,  default=[1/N for N in range(1,20)], nargs='+') #[1.00,0.57,0.54,0.52,0.50,0.47,0.45,0.42,0.40,0.38]

#Record
parser.add_argument('--draw_plot', type=bool, default=False, nargs='+')
parser.add_argument('--queue_rec_start', type=int, default=10)
parser.add_argument('--bin_size', type=int, default=60, help='cluster utilization record bin size in minute')

args = parser.parse_args(args=[])


