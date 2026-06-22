import networkx as nx
from gurobipy import *
from generator_jungeun.WFgenerator_tree import *
import matplotlib.pyplot as plt

def snapshot(n):

    # This function creates a batch of job DAGs and executors from the workflow generator.
    
    dags = {}
    
    for i in range(Totalsample):
        
        dags[i] = generator()
        deadline = random.randint(50,100)
        leafs = [n for (n, d) in dags[i].out_degree if d == 0]
        head = [node for node, in_degree in dags[i].in_degree() if in_degree == 0]
        
        # Add a terminal node

        dags[i].add_node(len(dags[i].nodes) + 1)
        
        for leaf in leafs:
            dags[i].add_edge(leaf,len(dags[i].nodes))

        updated_leaf = len(dags[i].nodes)



        for j in dags[i].nodes:

            dags[i].nodes[j]['dur'] = round(10*random.expovariate(1),3)
            dags[i].nodes[j]['memory'] = random.randint(100,8192)
            dags[i].nodes[j]['cpu'] = random.randint(2,6)
            dags[i].nodes[j]['gpu'] = random.randint(500,8192)
            dags[i].nodes[j]['moving_cost'] = 0.01 * dags[i].nodes[j]['memory']
            dags[i].nodes[j]['wt'] = random.randint(1, 10)
            dags[i].nodes[j]['wf'] = 1
            dags[i].nodes[j]['head'] = 0
            dags[i].nodes[j]['leaf'] = 0
            dags[i].nodes[j]['num_successors'] = len(list(dags[i].successors(j)))
            dags[i].nodes[j]['ready_time'] = 0
            dags[i].nodes[j]['deadline'] = deadline

            if j in head:
                
                dags[i].nodes[j]['ready_time'] = random.randint(5,10)
                dags[i].nodes[j]['head'] = 1

            # Setting resource requirements for the terminal node

            dags[i].nodes[updated_leaf]['dur'] = 0
            dags[i].nodes[updated_leaf]['memory'] = 0
            dags[i].nodes[updated_leaf]['cpu'] = 0
            dags[i].nodes[updated_leaf]['gpu'] = 0
            dags[i].nodes[updated_leaf]['moving_cost'] = 0
            dags[i].nodes[updated_leaf]['leaf'] = 1

            for k in dags[i].nodes:
                if k in list(dags[i].successors(j)):
                    dags[i][j][k]['neg_dur'] = - dags[i].nodes[j]['dur']
                    dags[i][j][k]['wf'] = 1

        for j in dags[i].nodes:
            
            dags[i].nodes[j]['cp_dur'] = - round(nx.shortest_path_length(dags[i], j, updated_leaf, weight = 'neg_dur'),3)
            dags[i].nodes[j]['cp_len'] = len(nx.shortest_path(dags[i], j, updated_leaf, weight = 'neg_dur'))
                
       
    dag_batch = nx.disjoint_union_all([dags[i] for i in dags])

    # CREATING EXECUTORS

    num_exec = random.randint(2,4)
    cpu_config = [8,16,32,24]
    gpu_config = [8192,16384,24576,32768]
    memory_config = [8192,16384,32768,65536,131072]
    keys = [i for i in range(len(dag_batch.nodes),len(dag_batch.nodes)+num_exec)]
    values = [{"cpu":random.choice(cpu_config),"gpu":random.choice(gpu_config),"memory":random.choice(memory_config),"wf":0} for _ in range(num_exec)]
    executors = {k:v for k,v in zip(keys,values)}
    dag_batch.add_nodes_from(executors.items())
    wf_nodes = [o for o in dag_batch.nodes if dag_batch.nodes[o]['wf'] == 1]
    exec_nodes = [o for o in dag_batch.nodes if dag_batch.nodes[o]['wf'] == 0]

    for i in wf_nodes:
        for j in exec_nodes:
            dag_batch.add_edge(i,j)
            dag_batch[i][j]['wf'] = 0

    # pos = nx.bipartite_layout(dag_batch, nodes=wf_nodes,align='vertical')
    # nx.draw_networkx(dag_batch,pos)

    nx.write_gml(dag_batch,"/Users/vivek/Documents/PhD/UIUC/Research/IBM_Project/GNN+DP/training/wf_samples/3/"+str(n+1)+"_wf_"+str(Totalsample)+"_"+str(len(wf_nodes))+"-"+str(len(executors))+".gml")

    return dag_batch, wf_nodes, exec_nodes


def mip_solution_simp(dag_batch,input_name):

    # Solving the MIP using Gurobi

    # CREATING THE GUROBI MODEL

    wf_nodes = [o for o in dag_batch.nodes if dag_batch.nodes[o]['wf'] == 1]
    exec_nodes = [o for o in dag_batch.nodes if dag_batch.nodes[o]['wf'] == 0]

    # model = Model(str(n+1)+"_wf_"+str(Totalsample)+"_"+str(len(wf_nodes))+"-"+str(len(exec_nodes)))
    model = Model(input_name)
    M = 10000
    C = 0.5
    
    # model.Params.LogToConsole = 0
    
    # CREATING ALL THE REQUIRED VARIABLES   

    #Continuous variables

    s = model.addVars([o for o in wf_nodes],lb =0,vtype='C')
    f = model.addVars([o for o in wf_nodes],lb=0,vtype='C')
    g = model.addVars([o for o in wf_nodes],lb =0,vtype='C')
    m = model.addVars([o for o in wf_nodes],lb=0,vtype='C')
    # gamma = model.addVars([o for o in wf_nodes],lb=0,vtype='C')
    t = model.addVars([o for o in wf_nodes],lb=0,vtype='C')

    #Binary Variables

    x = model.addVars([(o,e) for o in wf_nodes for e in exec_nodes],vtype='B')
    y = model.addVars([(e,a,b) for e in exec_nodes for a in wf_nodes for b in wf_nodes],vtype='B') 
    z = model.addVars([(a,b) for a in wf_nodes for b in wf_nodes],vtype='B')
    delta = model.addVars([(a,b) for a in wf_nodes for b in wf_nodes],vtype='B')
    # beta = model.addVars([o for o in wf_nodes],vtype='B')

    #Integer Variables
    c = model.addVars([o for o in wf_nodes],vtype='I')


    # ------------------------------CONSTRAINTS----------------------------------------------

    #(1) All operations should be assigned to an executor

    for o in wf_nodes:
        model.addConstr(sum(x[o,e] for e in exec_nodes) == 1)

    # (2) Start time should be after ready time

    for h in wf_nodes:
        if dag_batch.nodes[h]['head'] == 1:
            model.addConstr(s[h] >= sum(x[(h,e)] for e in exec_nodes) * dag_batch.nodes[h]['ready_time'])

    # (3) Precedence Constraint

    for a in wf_nodes:
        for b in [i for i in list(dag_batch.successors(a)) if dag_batch.nodes[i]['wf'] == 1]:
            model.addConstr(s[b] >= f[a] + (z[(a,b)] * dag_batch.nodes[a]['moving_cost']) - M * (1 - sum(x[(b,e)] for e in exec_nodes)))


    # A BUNCH OF CONSTRAINTS

    # leafs = [n for (n, d) in dag_batch.out_degree if d == 0]
    leafs = [node for node in wf_nodes if dag_batch.out_degree(node) == 0]

    for o in wf_nodes:
        
        # (4): Ensures that the finish time = start time + duration

        model.addConstr(f[o] == s[o] + dag_batch.nodes[o]['dur'])
        
        # (5)(a): Resource Constraints - Upper bounds

        model.addConstr(c[o] <= sum(x[(o,e)] * dag_batch.nodes[e]['cpu']  for e in exec_nodes))
        model.addConstr(g[o] <= sum(x[(o,e)] * dag_batch.nodes[e]['gpu']  for e in exec_nodes))
        model.addConstr(m[o] <= sum(x[(o,e)] * dag_batch.nodes[e]['memory']  for e in exec_nodes))

        # (5)(b): Resource Constraints - Lower bounds

        # model.addConstr(c[o] <= sum(x[(o,e)] * dag_batch.nodes[o]['cpu']) for e in exec_nodes)
        # model.addConstr(g[o] <= sum(x[(o,e)] * dag_batch.nodes[o]['gpu']) for e in exec_nodes)
        # model.addConstr(m[o] <= sum(x[(o,e)] * dag_batch.nodes[o]['memory']) for e in exec_nodes)

        # (6) Deadline Constraints
        
        if dag_batch.nodes[o]['leaf'] == 1:

            model.addConstr(t[o] >= f[o] - dag_batch.nodes[o]['deadline'])
            
            # Hard Deadline Constraints
            # model.addConstr(f[o] <= S.nodes[o]['deadline'])
            
            # # Soft Deadline Constraints

            # model.addConstr(f[o] - dag_batch.nodes[o]['deadline'] <= M * beta[o])
            # model.addConstr(dag_batch.nodes[o]['deadline'] - f[o] <= M * (1-beta[o]))
            # model.addConstr(gamma[o] >= ((f[o] - dag_batch.nodes[o]['deadline'])) - (M * (1 - beta[o])))
            # model.addConstr(gamma[o] <= M * beta[o])

        
        for o_dash in wf_nodes:
            
            if o != o_dash:
                
                
                model.addConstr(s[o] >= s[o_dash] + dag_batch.nodes[o_dash]['dur'] - (M * (1 - delta[(o,o_dash)])) - (M * z[(o,o_dash)]))    
                model.addConstr(s[o] - s[o_dash] <= (M * delta[(o,o_dash)]))
                model.addConstr(s[o_dash] - s[o] <= (M * (1 - delta[(o,o_dash)])))
                model.addConstr(delta[(o,o_dash)] == 1 - delta[(o_dash,o)])
                
                # (7)(a): Moving cost constraint                
                
                model.addConstr(z[(o,o_dash)] == sum(y[(e,o,o_dash)] for e in exec_nodes)/2)
                model.addConstr(z[(o,o_dash)] == z[(o_dash,o)])
                
                # 7(b): Moving cost constraint
                
                for e in exec_nodes:
                    model.addConstr(y[(e,o,o_dash)] <= x[(o,e)] + x[(o_dash,e)])
                    model.addConstr(y[(e,o,o_dash)] >= x[(o,e)] - x[(o_dash,e)])
                    model.addConstr(y[(e,o,o_dash)] >= x[(o_dash,e)] - x[(o,e)])
                    model.addConstr(y[(e,o,o_dash)] <= 2 - (x[(o,e)] + x[(o_dash,e)]))
                    model.addConstr(y[(e,o,o_dash)] == y[(e,o_dash,o)])

    # Setting delta[o,o_dash] such that all descendants of a node are hard-coded to be 0

    # for o in wf_nodes:
    #     for desc in list(nx.descendants(dag_batch,o)):
    #         if desc in wf_nodes:
    #             model.addConstr(delta[o,desc] == 0)
    
    
    # OBJECTIVE FUNCTION 

    # obj = ((1/Totalsample) * quicksum(dag_batch.nodes[o]['wt'] * (f[o] + gamma[o]) for o in wf_nodes if dag_batch.nodes[o]['leaf'] == 1))
    obj = ((1/Totalsample) * quicksum(dag_batch.nodes[o]['wt'] * (f[o] + t[o]) for o in wf_nodes if dag_batch.nodes[o]['leaf'] == 1))

    # SOLVING THE MODEL!

    model.setObjective(obj)
    # print("Solving:",input_name)
    model.optimize()


    #------------------------------------------SOLUTION-------------------------------------------------------

    # STORING RESULTS

    # Check if an optimal solution is found
    
    if model.status == GRB.OPTIMAL:
        print("Optimal solution found!")
        # for e in exec_nodes:
        #     dag_batch.nodes[e]['schedule'] = {}
        # for o in wf_nodes:
        #     for e in exec_nodes:
        #         if x[(o,e)].x == 1:
        #             dag_batch.nodes[e]['schedule'][o] = (s[o].x,dag_batch.nodes[o]['dur'])

        return model,x,delta
        
        # model.write("/Users/vivek/Documents/PhD/UIUC/Research/IBM_Project/GNN+DP/training/opt_sol/3/"+input_name+".mps")
        # model.write("/Users/vivek/Documents/PhD/UIUC/Research/IBM_Project/GNN+DP/training/opt_sol/3/"+input_name+".sol")
        # print(input_name + " model and solution written successfully.")
    else:
        print("No solution found!")





