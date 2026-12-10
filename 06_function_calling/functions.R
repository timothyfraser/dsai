# functions.R

# This script contains functions used for multi-agent orchestration in R.

#' @name check_permission
#' @title Check one tool call against a list
#' @description Decides what happens to one tool call: "allow", "ask" or "deny".
#' @param name The name of the tool the model asked for.
#' @param args A list of the arguments the model asked for.
#' @param tools A list of the tool metadata that was offered to the model.
#' @param permissions A list of rules named 'allow', 'ask' and 'deny', plus a 'default'. If NULL, any tool that was offered may run.
#' @return "allow", "ask" or "deny"
#' @export
check_permission = function(name, args, tools, permissions = NULL){

  # A tool that was never offered never runs
  offered = sapply(tools, function(tool) tool[["function"]]$name)
  if(!name %in% offered) { return("deny") }
  if(is.null(permissions)) { return("allow") }

  # Write the call the way the rules do, eg. save_draft(drafts/release.md)
  # The part in brackets is the tool's first required input.
  required = tools[[match(name, offered)]][["function"]]$parameters$required
  target = if(length(required) > 0) { args[[ required[[1]] ]] } else { "" }
  if(is.list(target) && length(target) == 1) { target = target[[1]] }
  # Only one plain piece of text can match a rule. A list, a number or nothing is refused.
  if(!is.character(target) || length(target) != 1 || is.na(target)) { return("deny") }
  # Rules match the real place a path leads, after any shortcut or .. is followed,
  # written from the folder you run in: ./drafts/a.md and drafts/a.md are the same file.
  if(nchar(target) > 0) {
    # Follow the part of the path that exists; a new file's name is added back at the end
    resolve = function(p) {
      # A shortcut whose target is missing still leads somewhere: follow it
      link = Sys.readlink(p)
      if(!is.na(link) && nzchar(link) && !file.exists(p)) { return(resolve(if(startsWith(link, "/")) link else file.path(dirname(p), link))) }
      if(file.exists(p) || dirname(p) == p) {
        # On Windows such a shortcut exists but cannot be opened, so it is refused
        if(is.na(suppressWarnings(file.mtime(p)))) { stop("cannot open ", p) }
        return(normalizePath(p, winslash = "/", mustWork = TRUE))
      }
      # A folder that does not exist is no shortcut, so work out . and .. by hand
      if(basename(p) == "..") { return(dirname(resolve(dirname(p)))) }
      if(basename(p) == ".") { return(resolve(dirname(p))) }
      file.path(resolve(dirname(p)), basename(p))
    }
    real = tryCatch(resolve(target), error = function(e) NA)
    # A shortcut that leads nowhere, or a .. still left in the path, is refused
    if(is.na(real) || ".." %in% strsplit(real, "/")[[1]]) { return("deny") }
    here = paste0(normalizePath(getwd(), winslash = "/"), "/")
    target = if(startsWith(real, here)) { substring(real, nchar(here) + 1) } else { real }
  }
  call = paste0(name, "(", target, ")")

  # Does the call match any rule in a list? In a rule, * means anything.
  matches = function(rules) {
    any(unlist(lapply(rules, function(rule) { grepl(utils::glob2rx(rule), call) })))
  }

  # The strictest answer wins: deny, then ask, then allow
  if(matches(permissions$deny)) { return("deny") }
  if(matches(permissions$ask)) { return("ask") }
  if(matches(permissions$allow)) { return("allow") }

  # No rule matched? Then the default.
  if(is.null(permissions$default)) { return("deny") }
  return(permissions$default)
}

#' @name ask_person
#' @title Ask the person at the keyboard
#' @description Asks whether one tool call may run. If nobody is there to ask, the answer is no.
#' @param name The name of the tool the model asked for.
#' @param args A list of the arguments the model asked for.
#' @return TRUE or FALSE
#' @export
ask_person = function(name, args){
  if(!interactive()) {
    cat("Nobody is here to ask, so the answer is no.\n")
    return(FALSE)
  }
  reply = readline(paste0("The agent wants to run ", name, " with ", toString(args), ". Let it? (y/n) "))
  return(tolower(trimws(reply)) == "y")
}

#' @name agent
#' @title Agent Wrapper Function
#' @description A helper wrapper function that will run a single agent, with or without tools.
#' @param messages A list of messages to be sent to the agent. Must be created using \code{ollamar::create_message()}.
#' @param model The model to be used for the agent.
#' @param output The output format to be used for the agent. Options are "text", "jsonlist", "tools", "df", and more. See \code{ollamar::chat} for more options.
#' @param tools A list of tools metadata to be used for the agent.
#' @param all If TRUE, return all responses from the agent (eg. all values of the tool call result list.) If FALSE, return only the last response.
#' @param permissions What the agent may do. See \code{check_permission()}.
#' @note If the agent has tools, those tools must be named as objects in the **global environment**.
#' @note If the agent has tools, perform a tool call.
#' @note If the agent has NO tools, perform a standard chat.
#' @importFrom ollamar chat
#' @return A list of responses from the agent.
#' @export 
agent = function(messages, model = "granite4:3b", output = "text", tools = NULL, all = FALSE, permissions = NULL){

    # # Testing values
    # messages = create_message(role = "user", content = "Add 3 + 5.")
    # # Define a function to be used as a tool
    # add_two_numbers = function(x, y){
    #     return(x + y)
    # }

    # # Define the tool metadata as a list
    # tool_add_two_numbers = list(
    #     type = "function",
    #     "function" = list(
    #         name = "add_two_numbers",
    #         description = "Add two numbers",
    #         parameters = list(
    #             type = "object",
    #             required = list("x", "y"),
    #             properties = list(
    #                 x = list(type = "numeric", description = "first number"),
    #                 y = list(type = "numeric", description = "second number")
    #             )
    #         )
    #     )
    # )
    # tools = list(tool_add_two_numbers); 
    # model = "granite4:3b"; 
    # output = "tools";

    # If the agent has NO tools, perform a standard chat
    if(is.null(tools)) {
        resp = chat(model = model, messages = messages, output = output, stream = FALSE)
        return(resp)
    } else {
        
    # If the agent has any tools, perform a tool call
    resp = chat(model = model, messages = messages, tools = tools, output = output, stream = FALSE)

    # For any given tool call, execute the tool call
    n_resp = length(resp)
    if(n_resp > 0){
    for(i in 1:n_resp) {
    # i = 1
    # Check the call against the list before anything runs
    decision = check_permission(resp[[i]]$name, resp[[i]]$arguments, tools, permissions)
    if(!is.null(permissions)) { cat(resp[[i]]$name, ": ", decision, "\n", sep = "") }
    if(decision == "ask") {
      if(ask_person(resp[[i]]$name, resp[[i]]$arguments)) { decision = "allow" }
    }
    # Save the result of the tool call in an 'output' field 
    if(decision == "allow") {
      resp[[i]]$output = do.call(resp[[i]]$name, resp[[i]]$arguments)
    } else {
      resp[[i]]$output = paste0("Not allowed: ", resp[[i]]$name)
    }
    }
    }
    if(all) { return(resp) } else { return(resp[[n_resp]]$output) }
    }

}

agent_run = function(role, task, tools = NULL, output = "text",model = MODEL, permissions = NULL){
  # Testing values
  # role = role2; task = df_as_text(result1); 
  # tools = NULL; output = "text"; model = MODEL;

  # Define the messages to be sent to the agent
  messages = create_messages(
    create_message(role = "system", content = role),
    create_message(role = "user", content = task)
  )

  # Run the agent
  resp = agent(messages = messages, model = model, output = output, tools = tools, permissions = permissions)
  return(resp)

}


#' @name df_as_text
#' @title Convert a data.frame to a text string
#' @description Converts a data.frame to a text string using knitr::kable().
#' @param df The data.frame to convert to a text string.
#' @return A text string.
#' @export
df_as_text = function(df){
  tab = knitr::kable(df, format = "markdown")
  tab = as.character(tab)
  tab = paste0(tab, collapse = "\n")
  return(tab)
}
