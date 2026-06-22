from __future__ import print_function
import random as rand
import math, random
from parameter_set import *
#from generator_jungeun.parameter_set import *

import matplotlib.pyplot as plt
import networkx as nx

Width = args.Width
Depth = args.Depth
Max_children = args.Max_children
mu = args.mu
Totalsample = args.num_wf
Image_pool = ['alpine:3.7','alpine:3.11','alpine:latest','debian:9.4','node:9.1-alpine','docker/whalesay:latest','influxdb:1.2']


# samples from exponential distribution

def interarrival_t(mean):
    return -math.log(1.0 - random.random()) * mean

def generator():
    
    data = {'apiVersion': 'argoproj.io/v1alpha1','kind': 'Workflow'}
    # data['metadata']= {'generateName': 'sample'+ str(count)}
    data['metadata']= {'generateName': 'sample'}
    data['spec'] = {'entrypoint': 'DAG_template'}
    
    #Define DAG template
    
    data['spec']['templates'] = [{}]
    data['spec']['templates'][0]['name']= 'DAG_template'
    data['spec']['templates'][0]['dag']= {'tasks':[]}

    taskList = []
    taskIdx = 1
    for d in range(Depth):
        if d == 0:
            r = 1
        else:
            r = rand.randint(1,Width)
        taskList.append(list(range(taskIdx,taskIdx+r)))
        taskIdx = taskIdx+r


    #Determine dependancy
    Dependency = [[] for i in range(taskIdx-1)]
    for i in range(Depth):
        #Nodes at depth level:0 doesn't have any dependency
        if i == 0:
            for j in taskList[i]:
                pass
        #Nodes at depth level:1+ has at least one dependency on nodes at the upper level
        else:
            for j in taskList[i]:
                
                #Choose the number of precedent tasks (at least one, at most min[number of nodes at the upper level, Max_children])
                
                num_dependency = rand.randint(1,min(len(taskList[i-1]),Max_children))
                Dependency[j-1] = rand.sample(taskList[i-1],num_dependency)

    G = nx.DiGraph()
    G.add_edges_from([(j, i+1) for i in range(taskList[-1][-1]) for j in Dependency[i]])

    return G